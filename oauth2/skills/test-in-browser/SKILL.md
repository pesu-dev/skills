---
name: test-in-browser
description: Look at PESU OAuth2's pages in a real browser - sign-in, consent, device, portal, admin, settings, docs - in both themes, at phone and desktop widths, with the keyboard, in every state, and take screenshots for a PR that show no real data. Use after any change a person can see.
---

# Testing in a browser

Use a browser tool if you have one (Playwright, Claude in Chrome or similar). If you have none, say
so in the report: tests of components do not show what a page looks like.

## Rules

- **Local server only**, with the local MongoDB (`run-locally`). Never click through staging or
  production, and never as a real person.
- Never type a PESU Academy password. If the human wants a real sign-in tested, they type it.
- Screenshots show invented data. A picture of a consent screen, a token or a profile is data too.

## Get in

`flow.mjs session` (`run-locally`) prints a line to run in the console of the page. Then `/portal`,
`/settings` and `/admin` open. For the consent screen, run `flow.mjs code` once, which creates its
app, and open:

```
http://localhost:3000/oauth2/authorize?client_id=cli_local_code&redirect_uri=http://localhost:9000/callback&response_type=code&scope=openid%20name%20profile%20email%20phone%20offline_access&state=s&code_challenge=E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM&code_challenge_method=S256
```

Data scopes such as `attendance:read` send you to sign in first, because there is no stored
credential. To see their rows, use a component test.

## Look at

1. **Each state**: loading, empty, filled, an error from the server, done. Cause the error for real,
   for example by stopping MongoDB.
1. **Widths**: 375, 768 and 1440 pixels. Nothing may scroll sideways or be cut off.
1. **Both themes**, with the toggle, and a reload in the dark one.
1. **The keyboard**: reach everything with Tab, see where you are, open and close a drawer with
   Enter and Escape, and find the focus where it was before.
1. **Names**: every input and icon button has one. Text has enough contrast in both themes.
1. **Long content**: an app name of 60 characters, five redirect URIs, every scope.
1. **The console and the network tab**: no errors, no failed requests, no request sent twice, and
   nothing in an answer that the page does not need.
1. **Click twice, fast**, on whatever writes. Go back after submitting.

Compare with `main` before you call something a regression. Without a picture from before, say
"looks wrong", not "broke".

## Screenshots for the PR

Before and after, the same page and width, light and dark if both changed, cropped to what matters.
Look at each picture once more before you upload it. Say what is invented only if somebody could
mistake it, and never name an account.

## Report

A table of page, state, width, theme and result, then what you could not look at.
