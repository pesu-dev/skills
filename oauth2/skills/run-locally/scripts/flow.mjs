#!/usr/bin/env node
/**
 * Runs PESU OAuth2's sign-in flows against a server on this machine, without a PESU Academy login.
 *
 *   node --env-file=.env .agents/skills/run-locally/scripts/flow.mjs code      # authorization code, refresh, revoke
 *   node --env-file=.env .agents/skills/run-locally/scripts/flow.mjs device    # device flow
 *   node --env-file=.env .agents/skills/run-locally/scripts/flow.mjs session   # a signed-in student, for a browser
 *
 * Needs the server (`pnpm dev`) and the MongoDB of docker-compose.yml, and the MONGODB_URI and SESSION_SECRET the
 * server uses. It writes one invented student, who is an admin too, and one app per flow, and signs the session cookie
 * itself instead of signing in. So it covers the proxy, the gates and the tokens, but not PESU Academy or the vault.
 *
 * Prints a line per step and exits 1 if one did not do what it should. Refuses anything that is not local.
 */
import { createHash, randomBytes } from 'node:crypto';
import { SignJWT } from 'jose';
import mongoose from 'mongoose';

const command = process.argv[2];
const base = process.env.BASE_URL || 'http://localhost:3000';
const mongoUri = process.env.MONGODB_URI;
const secret = process.env.SESSION_SECRET;
// The last one is this machine, seen from a container
const local = ['localhost', '127.0.0.1', 'host.docker.internal'];

function stop(message) {
  console.error(message);
  process.exit(1);
}

if (!['code', 'device', 'session'].includes(command)) stop('Usage: flow.mjs code | device | session');
if (!mongoUri || !secret) stop('Set MONGODB_URI and SESSION_SECRET to what the server uses (node --env-file=.env ...).');
if (!local.includes(new URL(base).hostname)) stop(`Refusing ${base}: it is not on this machine.`);
if (!local.includes(new URL(mongoUri.replace(/^mongodb(\+srv)?:/, 'http:')).hostname)) stop('Refusing a MongoDB that is not on this machine.');

const student = {
  sub: 'usr_local_student',
  name: 'Local Student',
  prn: 'PES1202099999',
  srn: 'PES1UG20CS999',
  program: 'Bachelor of Technology',
  branch: 'Computer Science and Engineering',
  semester: 'Sem-6',
  section: 'A',
  campus: 'RR',
  email: 'student@pes.edu',
  phone: '0000000000',
};
const redirectUri = 'http://localhost:9000/callback';
const client = {
  client_id: `cli_local_${command}`,
  name: `Local ${command} app`,
  owner_sub: 'usr_local_owner',
  redirect_uris: [redirectUri],
  publishing_status: 'production',
  delegated_allowed: false,
  device_flow_enabled: command === 'device',
  token_endpoint_auth_method: 'none',
};

const cookie = `pesu_session=${await new SignJWT({ sub: student.sub, name: student.name, prn: student.prn })
  .setProtectedHeader({ alg: 'HS256' })
  .setIssuedAt()
  .setExpirationTime('30m')
  .sign(new TextEncoder().encode(secret))}`;

let failed = 0;
/** One step: what it should do, and whether it did. Prints the evidence, never a token. */
function check(name, ok, evidence) {
  if (!ok) failed += 1;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}: ${evidence}`);
}

async function call(path, { form, body, ...init } = {}) {
  const res = await fetch(new URL(path, base), {
    redirect: 'manual',
    ...(form || body ? { method: 'POST', body: form ? new URLSearchParams(form) : JSON.stringify(body) } : {}),
    ...init,
    headers: { origin: base, ...(body ? { 'content-type': 'application/json' } : {}), ...init.headers },
  });
  const text = await res.text();
  let json = {};
  try {
    json = JSON.parse(text);
  } catch {
    // A page or an empty body
  }
  return { status: res.status, location: res.headers.get('location') ?? '', text, json };
}

const token = (form) => call('/oauth2/token', { form: { client_id: client.client_id, ...form } });
const refused = (res, error) => [res.status === 400 && res.json.error === error, `${res.status} ${res.json.error}`];

async function codeFlow() {
  const verifier = randomBytes(32).toString('base64url');
  const scope = 'openid name profile email offline_access';
  const query = {
    client_id: client.client_id,
    redirect_uri: redirectUri,
    response_type: 'code',
    scope,
    state: 'state-1',
    nonce: 'nonce-1',
    code_challenge: createHash('sha256').update(verifier).digest('base64url'),
    code_challenge_method: 'S256',
  };
  const authorize = `/oauth2/authorize?${new URLSearchParams(query)}`;
  const exchange = (code, code_verifier) =>
    token({ grant_type: 'authorization_code', code, code_verifier, redirect_uri: redirectUri });

  let res = await call(authorize);
  check('signed out, authorize asks to sign in', res.location.includes('/login?return_to='), `${res.status} ${res.location.split('?')[0]}`);
  res = await call(authorize, { headers: { cookie } });
  check('signed in, it asks for consent', res.status === 200 && res.text.includes(client.name), `${res.status}, a page`);

  res = await call('/api/internal/consent', {
    headers: { cookie },
    body: { clientId: client.client_id, redirectUri, scope, state: query.state, nonce: query.nonce, codeChallenge: query.code_challenge, codeChallengeMethod: 'S256', action: 'allow' },
  });
  const back = new URL(res.json.redirectTo ?? redirectUri).searchParams;
  check('consent gives a code and the state', Boolean(back.get('code')) && back.get('state') === query.state, `${res.status} ${[...back.keys()]}`);

  const tokens = await exchange(back.get('code'), verifier);
  check('the code gives tokens', tokens.status === 200 && Boolean(tokens.json.id_token && tokens.json.refresh_token), `${tokens.status} ${Object.keys(tokens.json)}`);
  check('the code works once', ...refused(await exchange(back.get('code'), verifier), 'invalid_grant'));

  res = await call(authorize, { headers: { cookie } });
  const second = new URL(res.location || redirectUri).searchParams.get('code');
  check('with consent given, no screen', Boolean(second), `${res.status}, back to the app`);
  check('a wrong verifier is refused', ...refused(await exchange(second, 'x'.repeat(43)), 'invalid_grant'));

  const headers = { authorization: `Bearer ${tokens.json.access_token}` };
  res = await call('/api/v1/userinfo', { headers });
  check('userinfo returns the claims asked for', res.json.sub === student.sub && !('phone_number' in res.json), `${res.status} ${Object.keys(res.json)}`);
  res = await call('/api/v1/attendance', { headers });
  check('data without its scope is refused', res.status === 403, `${res.status} ${res.json.error}`);

  const refresh = (refresh_token) => token({ grant_type: 'refresh_token', refresh_token });
  const rotated = await refresh(tokens.json.refresh_token);
  check('refresh gives a new pair', rotated.status === 200 && rotated.json.refresh_token !== tokens.json.refresh_token, `${rotated.status}`);
  check('the old refresh token is refused', ...refused(await refresh(tokens.json.refresh_token), 'invalid_grant'));
  check('and using it ended the new one', ...refused(await refresh(rotated.json.refresh_token), 'invalid_grant'));

  res = await call(`/api/internal/settings?action=consent&client_id=${client.client_id}`, { method: 'DELETE', headers: { cookie } });
  check('the student revokes the app', res.status === 200, `${res.status}`);
  res = await call(authorize, { headers: { cookie } });
  check('and is asked again', res.status === 200, `${res.status}, a page`);
}

async function deviceFlow() {
  const start = await call('/oauth2/device_authorization', { form: { client_id: client.client_id, scope: 'openid name' } });
  check('the device gets its codes', start.status === 200 && /^\w{4}-\w{4}$/.test(start.json.user_code ?? ''), `${start.status} ${Object.keys(start.json)}`);
  const poll = () => token({ grant_type: 'urn:ietf:params:oauth:grant-type:device_code', device_code: start.json.device_code });

  check('it waits for the student', ...refused(await poll(), 'authorization_pending'));
  check('asking again at once slows it down', ...refused(await poll(), 'slow_down'));
  let res = await call(`/device?user_code=${start.json.user_code}`, { headers: { cookie } });
  check('the student sees the app', res.status === 200 && res.text.includes(client.name), `${res.status}, a page`);
  res = await call('/api/internal/device', { headers: { cookie }, body: { userCode: start.json.user_code, action: 'allow' } });
  check('and approves', res.json.status === 'approved', `${res.status} ${res.json.status ?? res.json.error}`);
  res = await poll();
  check('the device gets tokens', res.status === 200, `${res.status} ${Object.keys(res.json)}`);
  check('the code works once', ...refused(await poll(), 'expired_token'));
}

try {
  await mongoose.connect(mongoUri, { dbName: process.env.DB_NAME || 'oauth2', serverSelectionTimeoutMS: 5000 });
  const db = mongoose.connection;
  const now = new Date();
  await db.collection('users').updateOne({ sub: student.sub }, { $set: { ...student, last_login_at: now, deleted_at: null }, $setOnInsert: { created_at: now } }, { upsert: true });
  await db.collection('admins').updateOne({ sub: student.sub }, { $setOnInsert: { added_at: now } }, { upsert: true });
  if (command !== 'session') {
    await db.collection('clients').updateOne({ client_id: client.client_id }, { $set: { ...client, updated_at: now }, $setOnInsert: { created_at: now } }, { upsert: true });
    await db.collection('consents').deleteOne({ sub: student.sub, client_id: client.client_id });
  }
  await mongoose.disconnect();

  if (command === 'code') await codeFlow();
  if (command === 'device') await deviceFlow();
  if (command === 'session') {
    console.log(`Open ${base}, run this in the console of the page, and reload. It lasts 30 minutes.\n`);
    console.log(`document.cookie = '${cookie}; path=/'`);
  }
} catch (err) {
  stop(`${err.message}${err.cause ? ` (${err.cause.message ?? err.cause.code})` : ''}`);
}

if (failed) stop(`${failed} step${failed === 1 ? '' : 's'} failed`);
