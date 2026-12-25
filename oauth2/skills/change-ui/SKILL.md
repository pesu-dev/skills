---
name: change-ui
description: Add or change a PESU OAuth2 page or component - sign-in, consent, device, portal, admin, settings, docs, public pages - in the shared PESU design, accessible, in light and dark, with every state handled. Use for anything a person sees.
---

# Changing the interface

Read "Pages" and "Words" in `.agents/pesudev-skills/oauth2/docs/conventions.md`. There are two kinds
of readers. Students see sign-in, consent and settings for a few seconds, mostly on a phone.
Developers spend longer in the portal and `/docs`.

## Before

- Look at the page as it is, and at the neighbours of what you add. Use what is in
  `src/components/ui/`: `Button`, `Card`, `Input`, `Drawer`, `InlineAlert`, `EmptyState`,
  `PageHeader`, `PageLoader`, `CopyableField`, `Badge`.
- A new look, a new font, an animation or a UI package is not part of a feature. Ask.
- The look is shared with the playground of pesu-dev/auth. If a token in `src/app/globals.css` has
  to change, say so in the PR: the other site should follow.

## Rules

- **A page never decides who may do something.** The route does. The page may hide a button.
- Server component unless it needs state. Do not pass a whole document to a client component:
  everything in its props is sent to the browser.
- Colours come from the tokens (`text-muted`, `bg-surface`, `border-line`). A colour that only works
  in one theme is a bug.
- Every request has four states: waiting (the button is disabled, or it is sent twice), empty,
  failed with the server's message in an `InlineAlert`, and done.
- Destroying something asks first, and says what will stop working. A secret is shown once, with a
  way to copy it, and the page says that it will not be shown again.
- Real elements: `button` for actions, `Link` for places, `label` for inputs. Status messages have a
  role, so that they are read out.
- Prevent the page from jumping when data arrives. Long names, long URLs and every scope at once
  must not break the layout.
- Text belongs to people: no internal names, no error codes alone, nothing that sounds like PES
  University runs this.

## Consent and sign-in

These two pages are why people can trust the project. Keep on the consent screen: the app's name,
who published it, where the student is sent back to, whether the app is in testing, each scope in
plain words, and the sentence about what is stored. Never preselect, hide, shorten or reorder to
make "Allow" more likely. "Deny" is as easy to reach.

## Prove it

- Testing Library: what a person sees and does, found by role and text. Each of the four states.
  Copy the setup of `tests/unit/app/settings-page.test.tsx`.
- `test-in-browser`, and screenshots for the PR, before and after.
