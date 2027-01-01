# Decisions taken while the owner was away

Night of 2026-12-31 to 2027-01-01. Each line was decided without asking, on the safest reading. Nothing
was committed, pushed, published or sent to WhatsApp. Change any of them by saying so.

## Something that went wrong

- While testing the screen reader, a setting of the real desktop was switched on by mistake
  (`org.gnome.desktop.a11y.applications screen-reader-enabled`). It was switched back within the session and the
  rest of that settings file was compared and is identical. The test sessions now keep settings in memory, so it
  cannot happen again.

## Two reviews of the new code

Two AI agents that did not write the code read it: one the linking, encryption and calls (18 points), the other the
window, lock and sound (25 points). The defects were fixed, most of them with a test of their own, and the checks
with the real program were repeated.
The worst ones were:

- settings that could not be read made the program connect directly instead of through the proxy;
- a server that stayed silent, or that let in and hung up, could hold the program for ever;
- erasing a forgotten passcode left the conversations in memory, and they came back after linking again;
- the lock left the number of unread conversations in the tray and on the taskbar, and earlier notices on screen;
- any program of the same user could pretend to be the file dialog or the login manager, or cut the app off from the desktop
  with one odd message.

Repeating the linking check found one more, which neither review saw: through a proxy, no time limit worked. It is fixed.

What stays as a limit:

- Several windows share the count of wrong passcodes through a file, so two tries at the very same moment may count as one.
- Whoever controls your session can delete the passcode record. The lock is for someone who sits at the computer.
- If the server takes the one-time keys and the connection ends before it says so, the next login offers them again.
- `logout` overwrites the files, but a solid-state disk may keep old copies.

## Needs the owner

| What | Why |
|---|---|
| Link a real phone | `docs/BETA.md` has the six steps. WhatsApp's terms do not allow unofficial clients and may block the number |
| An independent auditor | `docs/EXTERNAL_AUDIT.md` is ready to send |
| Native speakers for six languages | English, Spanish, French, German, Italian and Russian were written here |
| A run on Windows | Code for both programs was generated for Windows without errors, and not run. Three tests that need local sockets are skipped there. Continuous integration runs on the pull request |

## Permissions

- `apps/zazap-ui` gained `.Net` and `.Random`, as authorised. `.Clock` was authorised and not needed.
- `http` and `tls` are now named by `waclient` and the command line, and `tls.io` by `watransport`. They were
  already in use and no package was added.
- Blood stays at 0.0.28 although 0.0.30 exists, as the original brief asks.
- Public sources were read, not copied: Baileys (linking), xiph/opus (tables), PipeWire (sound protocol), and RFCs.

## Account

- Two locks before any contact: typing `--live` and `ZA_LIVE=1`.
- Keys are saved before the approval is confirmed. Database version 10 also keeps the account's signature.
- 30 one-time keys are made at the first link.
- After linking the device stays passive and the command ends. Messages stay on the phone and the server.
- A device unlinked from the phone is not wiped by itself: the person runs `logout`.
- Certificate dates of WhatsApp's own handshake are not checked, as in WhatsApp Web.
- With saved keys, a lost connection is tried again up to 8 times.
- The code is shown only on a terminal, and the proxy password comes only from `ZAZAP_PROXY_PASSWORD`.
- Linking by phone number was left out of the real path: only the QR code.

## Lock

- It protects the screen and does not encrypt the data. The app says so.
- Forgetting the passcode erases it **and** unlinks the device.
- A damaged passcode file keeps the app locked.
- Waking the computer locks the app when a time without use is set, whatever its length.
- Only the keyboard, the pointer and a screen reader count as use. Messages that arrive and sound that plays do not.
- While locked, the system's file dialogs are ignored when they answer.
- Unlinking empties the window: drafts, marks, recordings and what was received. Settings stay.

## Desktop

- Closing the window keeps the app in the tray only when a tray exists and the switch is on. It starts on.
- Opening a conversation marks it read. Under "Unread" it stays in the list until the filter changes.
- Pasting a copied file fills the form and waits for the button. Nothing is sent by pasting alone.
- A mail link passes on only the address, the subject and the text, never a file to attach.
- A lost connection to the desktop is looked for again, from 2 seconds up to every 10 minutes.
- Saving uses the system's dialog when there is one, and the downloads folder otherwise.
- The window title shows the unread count.
- A configured proxy is never replaced by a direct connection, and receives the server's name.

## Voice

- Opus was written in Blood, so no library is linked. Recordings use its music layer only.
- The microphone opens on a press and closes on pause, send, discard, lock or leaving the conversation.
- Recordings live in memory. Under 0.3 s they are dropped, and the limit is 1 hour.
- Sound pauses when the conversation leaves the screen. MP3, M4A and AAC do not play.

## Looks

- The system font was kept, with sizes adjusted to the references.
- Light theme green is `#04AA65`, the closest to the reference that keeps 3:1 contrast.
- Profile pictures come from the cache, with a drawn portrait when there is none. Fetching them from
  WhatsApp is not implemented.
- Colour emoji use the system's Noto font. The thumbs-up reaction keeps its drawn icon.
- Prices stay in reais and times in 24 hours in every language.
