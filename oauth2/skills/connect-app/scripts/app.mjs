/**
 * A small app that signs a student in with PESU OAuth2 through openid-client, a standard OpenID Connect library.
 *
 *   pnpm add openid-client        # in a folder outside the repository, with a copy of this file
 *   ISSUER=http://localhost:3000 CLIENT_ID=cli_... CLIENT_SECRET=sec_... node app.mjs
 *
 * SCOPE and PORT are optional. The app's redirect URI is http://localhost:9000/callback, or the same with PORT, and has
 * to be registered. Shows the claims, never a token.
 */
import http from 'node:http';
import * as oidc from 'openid-client';

const { ISSUER, CLIENT_ID, CLIENT_SECRET, SCOPE = 'openid name offline_access', PORT = '9000' } = process.env;
if (!ISSUER || !CLIENT_ID || !CLIENT_SECRET) {
  console.error('Set ISSUER, CLIENT_ID and CLIENT_SECRET.');
  process.exit(1);
}

const origin = `http://localhost:${PORT}`;
const redirect_uri = `${origin}/callback`;
// Checks the ID token's signature too. HTTP is allowed only because a local server has nothing else.
const execute = [oidc.enableNonRepudiationChecks, ...(ISSUER.startsWith('http:') ? [oidc.allowInsecureRequests] : [])];
const config = await oidc.discovery(new URL(ISSUER), CLIENT_ID, CLIENT_SECRET, undefined, { execute });

// One sign-in at a time is enough here. A real app keeps these three in the visitor's session.
let pending;

async function start() {
  pending = { verifier: oidc.randomPKCECodeVerifier(), state: oidc.randomState(), nonce: oidc.randomNonce() };
  return oidc.buildAuthorizationUrl(config, {
    redirect_uri,
    scope: SCOPE,
    state: pending.state,
    nonce: pending.nonce,
    code_challenge: await oidc.calculatePKCECodeChallenge(pending.verifier),
    code_challenge_method: 'S256',
  });
}

async function finish(url) {
  const { verifier, state, nonce } = pending ?? {};
  pending = undefined;
  const tokens = await oidc.authorizationCodeGrant(config, url, { pkceCodeVerifier: verifier, expectedState: state, expectedNonce: nonce });
  const claims = tokens.claims();
  const userinfo = await oidc.fetchUserInfo(config, tokens.access_token, claims.sub);
  const refreshed = tokens.refresh_token ? await oidc.refreshTokenGrant(config, tokens.refresh_token) : undefined;
  return { scope: tokens.scope, claims, userinfo, refresh: refreshed ? 'worked' : 'no refresh token: offline_access was not granted' };
}

http
  .createServer(async (req, res) => {
    const url = new URL(req.url, origin);
    try {
      if (url.pathname === '/') return res.writeHead(302, { location: (await start()).href }).end();
      if (url.pathname !== '/callback') return res.writeHead(404).end();
      return res.end(JSON.stringify(await finish(url), null, 2));
    } catch (err) {
      return res.writeHead(500).end(`${err.error ?? err.code ?? err.name}: ${err.error_description ?? err.message}\n`);
    }
  })
  .listen(Number(PORT), '127.0.0.1', () => console.log(`Open ${origin}`));
