# Zazap — Reconnaissance: full WhatsApp Web feature inventory

**Date:** 2026-12-30 · **Status:** Phase 0 reconnaissance (baseline, not counted in telemetry)

## 1. Method and sources

This inventory is the master catalog of everything WhatsApp Web exposes, plus the Linux desktop shell features users expect from a native client. It drives implementation order; features are implemented incrementally and their `Status` column is updated as they land.

Inspected / consulted:

- Installed **WhatSie 6.1.1** Flatpak (`com.ktechpit.whatsie`, Flathub commit `03fccd7…`, runtime `org.kde.Platform/x86_64/6.11`): metainfo, desktop entry, README and release notes (upstream `github.com/keshavbhatt/whatsie`, version 6.1.1 dated 2026-09-21).
- Official WhatsApp Help Center pages: About WhatsApp Web, About linked devices, How to link a device, About WhatsApp Web calling, How to make a voice call, About communities, About disappearing messages, How to pin a message, About kept messages, Turn chat lock on/off, Archive chats, How to find and follow WhatsApp Channels, Privacy at a Glance (Status/Channels), WhatsApp Groups page.
- WhatsApp/Meta announcement "Introducing WhatsApp Web Calling, Plus More New Features" (2026-07-28): web voice/video/group calls, Calls tab, call transfer, noise suppression, screen sharing, reactions.
- Open-source protocol references: `tulir/whatsmeow` README feature list (messages, groups, invites, typing, receipts, app state, retry receipts, status, calls/broadcast not implemented); Baileys is used as a behavioral cross-check during implementation.
- Secondary feature roundups used only to spot edge features, always marked `verify` until checked on the owner's own account.

**Privacy note:** No private chats, contacts, media, keys or account content were read. The installed WhatSie was launched only for process-tree measurements (RSS/PSS/CPU/process count) and terminated. Features behind a logged-in session are marked `verify` when they could not be confirmed from public docs.

**Caveat:** WhatsApp Web is proprietary and rolls out features per account/region/platform/browser. `Yes` means documented by WhatsApp; `Rollout` means announced but gradual; `Verify` means observed in roundups or reference clients but must be confirmed on the owner's own test account before scoping.

## 2. WhatSie 6.1.1 shell features (desktop parity goals)

WhatSie is a Qt 6 + QtWebEngine wrapper around `web.whatsapp.com`. Its own features (not provided by WhatsApp Web) are parity targets for the native Zazap desktop client:

| ID | WhatSie shell feature | Target |
|---|---|---|
| WS-01 | Native desktop notifications with contact avatars | M12 |
| WS-02 | System-tray icon with unread badge, mute, do-not-disturb | M12 |
| WS-03 | Taskbar/dock unread badge | M12 |
| WS-04 | Single instance + `--profile` multiple-account profiles | M12 |
| WS-05 | Autostart at login; start minimized to tray | M12 |
| WS-06 | Theme light/dark/follow-system kept in step with the web page | M12 |
| WS-07 | Voice, video and screen-share calls (Wayland via desktop portal) | M10 |
| WS-08 | Downloads manager with history, open folder, retry/cancel | M8 |
| WS-09 | Drag-and-drop and paste attachments | M8 |
| WS-10 | Zoom, interface scaling, optional smooth scrolling, refresh-rate option | M12 |
| WS-11 | System-language spell check with suggestions, multiple languages, custom `.bdic` dictionaries | M12 |
| WS-12 | Passcode app lock (PBKDF2), lock on start/hide/after idle | M12 |
| WS-13 | Privacy blur (reveal message text/media on hover) | M12 |
| WS-14 | Per-site camera, microphone, location and notification permissions | M12 |
| WS-15 | HTTP / SOCKS5 network proxy with authentication | M12 |
| WS-16 | `whatsapp:` scheme, `wa.me`, chat/group/channel links, `--new-chat`, share-text handling | M12 |
| WS-17 | Custom CSS injection for WhatsApp Web styling | M12 (optional) |
| WS-18 | Built-in "Report a bug" with diagnostics, last crash, no message content | M13 |
| WS-19 | Translations (i18n): German, Spanish, French, Italian, Portuguese (BR), Russian, + system auto | M12 |
| WS-20 | Fullscreen exit hint; Wayland/X11, HiDPI, NVIDIA/Wayland software fallback | M12 |
| WS-21 | JavaScript memory limit setting to bound long-running sessions | M12 (native equivalent: memory budget + cache bounds) |
| WS-22 | Reconnect after sleep/network outage (offline retry loop) | M5/M12 |

## 3. WhatsApp Web full feature catalog (to build gradually)

Legend — **Target:** `M1`–`M6` = protocol MVP milestones in ARCHITECTURE.md; `M7` groups; `M8` media; `M9` status/channels/communities; `M10` calls; `M11` business; `M12` desktop UX (WhatSie parity + native UX); `M13` hardening/packaging; `N/A` not possible on linked devices/Web. **Status:** `todo` (to implement), `verify` (confirm on own account), `n/a` (mobile-only/unsupported on Web).

### AUTH — Auth, onboarding, device linking

| ID | Feature | WhatsApp Web | Target | Status |
|---|---|---|---|---|
| AUTH-01 | Link device by QR code scan | Yes | M5 | verify — real exchange implemented (`login --live`) and tested against an independent local server; WhatsApp itself needs the owner's phone (#9) |
| AUTH-02 | Link device by phone number + pairing code | Yes | M5 | todo |
| AUTH-03 | Session restore / auto-login after restart | Yes | M5 | verify — saved keys log in again without a code, tested locally; live pending #9 |
| AUTH-04 | Multi-device: up to 4 linked devices, phone can be offline | Yes | M5 | todo |
| AUTH-05 | View linked devices list | Yes | M12 | todo |
| AUTH-06 | Log out a linked device / log out all devices | Verify | M12 | verify |
| AUTH-07 | Logout/unlink current browser session | Yes | M5 | verify — `logout --live` tells the account and wipes the keys, tested locally; live pending #9 |
| AUTH-08 | Primary account registration (phone only) | No (mobile only) | N/A | n/a |
| AUTH-09 | Re-link/refresh QR (ref/rotating QR) | Yes | M5 | verify — codes rotate (60 s, then 20 s), tested locally; live pending #9 |
| AUTH-10 | Encryption/security code verification per contact | Yes | M4 | todo |
| AUTH-11 | End-to-end encryption notice in chats | Yes | M4/M6 | todo |
| AUTH-12 | Screen lock for WhatsApp Web (passcode) | Rollout / verify | M12 | verify — passcode screen wired on Linux: locks on hide, on sleep and with the computer; Windows pending |
| AUTH-13 | Security notifications / 2-step verification visibility | Verify | M12 | verify |
| AUTH-14 | 14-day phone-activity and linked-device policy handling | Server-side | M5 | todo |
| AUTH-15 | Link via passkey / biometric | Verify | M12 | verify |

### CHAT — Chats and conversation management

| ID | Feature | WhatsApp Web | Target | Status |
|---|---|---|---|---|
| CHAT-01 | Chat list with recent activity ordering | Yes | M6 | verify — UI demo local (9 contacts, virtualized list); protocol mailbox pending M6 |
| CHAT-02 | Open 1:1 chat and group chat | Yes | M6/M7 | verify — UI demo local conversation switching; integrated chat pending M6/M7 |
| CHAT-03 | Start new chat (new-chat dialog/search) | Yes | M6 | todo |
| CHAT-04 | Pin chats | Yes | M7 | verify — app-state pin action + local chat_settings pin persisted (F2); UI wiring pending |
| CHAT-05 | Archive/unarchive chats; archived section | Yes | M7 | verify — app-state archive + local chat_settings archive persisted (F2); UI pending |
| CHAT-06 | Archive stays archived on new messages (behavior) | Yes | M7 | todo |
| CHAT-07 | Mute/unmute chat (duration, always) | Yes | M7 | verify — app-state mute + local chat_settings mute persisted (F2); duration/UI pending |
| CHAT-08 | Mark chat read/unread | Yes | M6 | todo |
| CHAT-09 | Delete chat | Yes | M7 | verify — local delete chat removes messages/settings/chat row (F2) |
| CHAT-10 | Clear chat (keep chat) | Yes | M7 | verify — local clear_chat deletes messages and returns count (F2) |
| CHAT-11 | Global search (chats, contacts, messages) | Yes | M7 | verify — local contact + message search (F1/F2); UI search pending |
| CHAT-12 | Search within chat; jump to message | Yes | M7 | verify — local chat-filtered message search returns hits; jump UI pending |
| CHAT-13 | Chat list filters (All/Unread/Favorites/Groups/Communities as available) | Rollout | M7 | verify — UI demo local (Todas/Não lidas/Favoritas/Grupos); communities pending |
| CHAT-14 | Custom Lists/Folders | No (Android/iPhone only) | N/A | n/a |
| CHAT-15 | Chat drafts | Yes | M6 | verify — UI demo per-chat drafts shown in the list; not persisted |
| CHAT-16 | Chat info/contact info side panel | Yes | M7 | todo |
| CHAT-17 | Block/unblock contact | Yes | M7 | todo |
| CHAT-18 | Report contact/business | Yes | M7 | todo |
| CHAT-19 | Chat lock (locked chats folder; secret code created on phone) | Yes | M9 | todo |
| CHAT-20 | Disappearing messages (24h/7d/90d) | Yes | M7 | todo |
| CHAT-21 | Default disappearing-message timer (Settings → Privacy) | Yes | M7 | todo |
| CHAT-22 | Keep message / Kept messages folder | Yes | M7 | todo |
| CHAT-23 | Pin messages (up to 4; 24h/7d/always banner) | Yes | M7 | todo |
| CHAT-24 | Star/unstar messages; starred messages view | Yes | M7 | todo |
| CHAT-25 | Chat wallpaper / theme | Verify | M12 | verify |
| CHAT-26 | Chat export | Verify | M13 | verify |
| CHAT-27 | Media visibility / gallery | Verify | M8 | verify |
| CHAT-28 | Unread per-chat counters and total badge | Yes | M6 | todo |
| CHAT-29 | Offline send queue / retry failed messages | Yes | M6 | verify — local outbox queue + bounded backoff/due/exhausted implemented; live transport retry pending |

### MSG — Message types and message actions

| ID | Feature | WhatsApp Web | Target | Status |
|---|---|---|---|---|
| MSG-01 | 1:1 text messages send/receive | Yes | M6 | verify — local protocol core implemented (Signal prekey/normal envelopes + store); live account pending owner-phone pairing |
| MSG-02 | Group text messages | Yes | M7 | verify — local sender-key group text core implemented; live account pending #9 |
| MSG-03 | Emoji picker / emoji insertion | Yes | M6 | verify — UI demo picker with 24 emoji the toolkit can draw, in one colour |
| MSG-04 | Rich text formatting: bold, italic, strikethrough, monospace | Yes | M6 | todo |
| MSG-05 | Bullet/numbered lists, quotes, inline code, code blocks | Yes | M6 | verify — UI demo local code block render/copy/composer insert; protocol messages pending M6 |
| MSG-06 | Reply/quote message | Yes | M6 | todo |
| MSG-07 | Forward message (single/multiple chats) | Yes | M6 | todo |
| MSG-08 | Multi-select messages (delete/forward/star) | Yes | M7 | todo |
| MSG-09 | React with emoji | Yes | M6 | todo |
| MSG-10 | Edit sent message | Yes (web verify) | M6 | verify |
| MSG-11 | Delete message for me / for everyone | Yes | M6 | todo |
| MSG-12 | Copy message text | Yes | M6 | verify — UI demo message menu |
| MSG-13 | Message info (sent/delivered/read/played, group readers) | Yes | M6/M7 | todo |
| MSG-14 | Delivery/read receipts (outgoing and sending) | Yes | M6 | verify — local protocol core implemented (receipt wire + status/outbox ack); live server pending |
| MSG-15 | Typing indicators | Yes | M6 | todo |
| MSG-16 | Presence/online state | Yes | M7 | todo |
| MSG-17 | Link previews (URL fetch/render) | Yes | M6 | todo |
| MSG-18 | Mentions (@) in groups | Yes | M7 | todo |
| MSG-19 | Polls: create, vote, view results, multiple choice | Yes | M9 | todo |
| MSG-20 | Events / calendar event invites | Yes (rollout) | M9 | todo |
| MSG-21 | Share contact card | Yes | M8 | todo |
| MSG-22 | Share static location | Yes | M8 | todo |
| MSG-23 | Live location (share/view on linked devices) | Verify | M8 | verify |
| MSG-24 | Pinned messages banner | Yes | M7 | todo |
| MSG-25 | View once messages (photo/video/voice, one-time view) | Yes | M8 | todo |
| MSG-26 | Disappearing messages envelope/timer handling | Yes | M7 | todo |
| MSG-27 | Message retry / decrypt retry receipts | Yes | M4/M6 | todo |
| MSG-28 | Delivery failure/reconnect resend | Yes | M6 | verify — local retry contract and outbox policy implemented; live reconnect resend pending |
| MSG-29 | Buttons/lists/interactive (business messages) | Verify | M11 | verify |
| MSG-30 | Payments (regional) | Verify/no | N/A/verify | n/a/verify |
| MSG-31 | Message search deep links / jump | Yes | M7 | todo |
| MSG-32 | Voice message transcripts | Rollout | M8 | verify |
| MSG-33 | Keep message in disappearing chat | Yes | M7 | todo |
| MSG-34 | Message reaction notifications | Yes | M6 | todo |

### MEDIA — Media, attachments, voice notes

| ID | Feature | WhatsApp Web | Target | Status |
|---|---|---|---|---|
| MEDIA-01 | Send photos (multiple, up to 100, captions) | Yes | M8 | verify — local single-image validation/encrypt/upload/caption core; multi-select/live pending |
| MEDIA-02 | Send videos (multiple, captions) | Yes | M8 | verify — local single-video validation/encrypt/upload/proto core; multi-select/live pending |
| MEDIA-03 | HD photo/video quality toggle | Yes | M8 | todo |
| MEDIA-04 | Send documents (up to 2 GB per file) | Yes | M8 | verify — local document limit/MIME validation/encrypt/upload core; live pending |
| MEDIA-05 | Document preview + PDF viewer/annotation (Adobe Acrobat integration) | Rollout | M8 | verify |
| MEDIA-06 | Voice messages: record, pause/resume, send | Yes | M8 | verify — record, pause, resume, discard and send wired in the UI demo on Linux (Opus in Blood); sending to a real contact pending #9 |
| MEDIA-07 | Voice messages: playback speed (1x/1.5x/2x), waveform, progress | Yes | M8 | verify — 1x/1.5x/2x at the same pitch, waveform, seek and progress wired on Linux |
| MEDIA-08 | Stickers: view, send, sticker picker | Yes | M8 | todo |
| MEDIA-09 | GIFs: search, send | Yes | M8 | todo |
| MEDIA-10 | Camera capture / webcam photo | Rollout/verify | M8 | verify |
| MEDIA-11 | Image/video viewer lightbox, zoom, gallery navigation | Yes | M8 | todo |
| MEDIA-12 | Download attachments; upload/download progress | Yes | M8 | verify — local upload/download manager, attempts/progress pause/retry/cache; live CDN pending #9 |
| MEDIA-13 | Drag-and-drop files into chat | Yes (browser) | M8/M12 | verify — admission and validation ready; the toolkit offers no drop event on Linux (attach button or paste instead) |
| MEDIA-14 | Paste images/files from clipboard | Yes (browser) | M8/M12 | verify — pasting a file copied in the file manager fills the attach form; pictures from the clipboard are not offered by the toolkit |
| MEDIA-15 | Open/save file with OS handler | Yes | M8/M12 | verify — system open and save dialogs on Linux through the desktop portal |
| MEDIA-16 | Sticker/GIF/sticker pack management | Partial | M8 | verify |
| MEDIA-17 | Media gallery per chat | Yes | M8 | todo |
| MEDIA-18 | Document/video/audio message types | Yes | M8 | verify — local waproto media message types + validation/encrypt/upload/download implemented; live pending |
| MEDIA-19 | Media download manager history | WhatSie WS-08 | M8/M12 | verify — local media records/status/attempts/eviction history; UI view pending M12 |
| MEDIA-20 | View once media handling (send + open once) | Yes | M8 | todo |
| MEDIA-21 | Image/file size and MIME validation | Yes | M8 | verify — local size/MIME/magic/filename/thumbnail validation implemented |
| MEDIA-22 | Link media encryption (AES-CBC/HMAC media keys) | Yes | M8 | verify — local HKDF media keys + AES-256-CBC/HMAC + tamper checks implemented |

### GROUP — Groups and communities

| ID | Feature | WhatsApp Web | Target | Status |
|---|---|---|---|---|
| GROUP-01 | Create group (name, participants) | Yes | M7 | verify — local metadata/role CRUD implemented; live server pending #9 |
| GROUP-02 | Group chat send/receive | Yes | M7 | verify — sender-key encrypt/decrypt + store core; live server pending #9 |
| GROUP-03 | Group info panel: description, members, media, links | Yes | M7 | verify — metadata model/wire/storage implemented; UI panel pending |
| GROUP-04 | Group icon/photo view | Yes | M7 | todo |
| GROUP-05 | Group participants: add/remove | Yes | M7 | verify — local role-checked add/remove implemented; live sync pending |
| GROUP-06 | Admin/member roles; promote/demote | Yes | M7 | verify — local superadmin/admin/member role enforcement implemented; live sync pending |
| GROUP-07 | Group invite link: create/copy/revoke | Yes | M7 | todo |
| GROUP-08 | Join group via invite link/preview | Yes | M7 | todo |
| GROUP-09 | Group join approvals (request/approve/reject) | Yes | M7 | todo |
| GROUP-10 | Group settings: who can send/edit info/add members | Yes | M7 | verify — announce-only/admin send + metadata edit enforcement implemented; full settings UI/live pending |
| GROUP-11 | Leave/exit group | Yes | M7 | verify — local leave + ownership transfer/delete implemented; live server pending |
| GROUP-12 | Delete group (admin) | Yes | M7 | verify — local superadmin delete implemented; live server pending |
| GROUP-13 | Group admin events/system messages | Yes | M7 | todo |
| GROUP-14 | Group disappearing messages (member/admin-only config) | Yes | M7 | todo |
| GROUP-15 | Groups in common | Yes | M7 | todo |
| GROUP-16 | Group mentions/replies/reactions | Yes | M7 | todo |
| GROUP-17 | Group polls/events | Yes | M9 | todo |
| GROUP-18 | Community: create/manage/join/leave | Yes | M9 | verify — local create/edit/member roles/join/leave/delete core; live pending #9 |
| GROUP-19 | Community announcement group | Yes | M9 | verify — local announcement group association + node; live pending #9 |
| GROUP-20 | Community subgroups: add existing/create | Yes | M9 | verify — local add/remove/list existing groups (max 50); creating new subgroups pending |
| GROUP-21 | Community members/admins list | Yes | M9 | verify — local owner/admin/member role store + listing; live pending |
| GROUP-22 | Community invite links | Yes | M9 | todo |
| GROUP-23 | Group audio/video calls (up to 32) | Yes (rollout) | M10 | verify — local group call kinds + host participants cap 32 + signaling state; live media pending |
| GROUP-24 | Community info/icon/description | Yes | M9 | verify — local name/description metadata + edit; icon/media pending |
| GROUP-25 | Group join request notifications | Yes | M7 | todo |
| GROUP-26 | Group membership app-state sync | Yes | M4/M7 | verify — local group metadata/membership + app-state core; live server sync pending #9 |
| GROUP-27 | Broadcast lists | No (linked devices unsupported) | N/A | n/a |

### STATUS — Status updates

| ID | Feature | WhatsApp Web | Target | Status |
|---|---|---|---|---|
| STATUS-01 | View status updates from contacts | Yes | M9 | verify — local feed/TTL/kept/delete/views core; live pending #9 |
| STATUS-02 | Mark status as viewed / viewer list | Yes | M9 | verify — local views, viewer list owner check, dedup view events implemented |
| STATUS-03 | Post text/photo/video status | Yes (verify on account) | M9 | verify — local text/image/video metadata validation+post; live media upload pending |
| STATUS-04 | Delete own status | Yes (verify on account) | M9 | verify — local owner soft-delete implemented |
| STATUS-05 | Reply to status / react to status | Yes (verify) | M9 | verify — local reactions/replies stored per viewer + view events |
| STATUS-06 | Status privacy/audience settings | Verify | M9 | verify — local audience validation/flag persisted; live enforcement pending |
| STATUS-07 | Mute status notifications / unseen ring | Verify | M9 | verify — local muted flag persisted; UI/unseen ring pending |
| STATUS-08 | Status mentions/links/formatting | Verify | M9 | verify |
| STATUS-09 | Status archive/kept | Verify | M9 | verify — local kept flag preserves status and blocks post-expiry keep; live pending |

### CHANNEL — Channels (Newsletters)

| ID | Feature | WhatsApp Web | Target | Status |
|---|---|---|---|---|
| CHANNEL-01 | Channels list / followed channels | Yes | M9 | verify — local list + following filter; live sync pending |
| CHANNEL-02 | Channels directory: search, categories, region, popular/new | Yes | M9 | todo |
| CHANNEL-03 | Channel preview before follow | Yes | M9 | verify — local metadata load/preview state contract; UI preview pending |
| CHANNEL-04 | Follow/unfollow channel | Yes | M9 | verify — local follow/unfollow + follower count + contract implemented |
| CHANNEL-05 | Channel update feed (text/media/links) | Yes | M9 | verify — local update post/feed/delete with text/media_id; live pending |
| CHANNEL-06 | Channel info (description, verified badge, followers) | Yes | M9 | verify — local metadata + WABinary node implemented |
| CHANNEL-07 | Channel notifications on/off / mute | Yes | M9 | verify — local muted flag via follow spec; live notifications pending |
| CHANNEL-08 | React to channel updates | Yes | M9 | verify — local reactions + view events implemented; live pending |
| CHANNEL-09 | Forward/share channel updates | Yes | M9 | todo |
| CHANNEL-10 | Create/manage own channel | Yes (rollout/verify) | M9 | verify — local create/channel metadata + update post/delete core; live pending |
| CHANNEL-11 | Channel links deep-link handling | Yes | M9/M12 | todo |
| CHANNEL-12 | Channel admin posts/edits? | Verify | M9 | verify |

### CALL — Calls (Web calling rollout since 2026-07-28)

| ID | Feature | WhatsApp Web | Target | Status |
|---|---|---|---|---|
| CALL-01 | 1:1 voice call | Yes (rollout) | M10 | verify — local lifecycle/SDP/signaling; RTP, SRTP, STUN and jitter buffer in `pkg/wartc` tested offline; DTLS, sockets and WhatsApp's own transport pending |
| CALL-02 | 1:1 video call | Yes (rollout) | M10 | verify — local lifecycle/video SDP/media toggle core; live WebRTC media pending |
| CALL-03 | Group voice/video calls | Yes (rollout) | M10 | verify — local group call kinds/participants max 32/signaling state; live media pending |
| CALL-04 | Incoming call notification/ringing/accept/reject | Yes | M10 | verify — local lifecycle and call screen; calls from a real contact pending |
| CALL-05 | Mute/unmute microphone; video on/off; device selection | Yes | M10 | verify — local mute/video/noise/screen state + permission gating; device selection pending |
| CALL-06 | End call controls and call duration | Yes | M10 | verify — local end/ended_at/duration_s core implemented |
| CALL-07 | Call reactions | Yes | M10 | verify — signaling reaction node kind supported; local reaction state/UI pending |
| CALL-08 | Screen sharing | Yes | M10 | verify — local screen-share flag gated by video kind/enabled video/screen permission + SDP/signal; live capture pending |
| CALL-09 | Calls tab + call history/favorites | Yes | M10 | verify — local call history/favorites/missed events stored; UI tab pending M12 |
| CALL-10 | Call transfer between phone and Web/desktop | Yes (rollout) | M10 | todo |
| CALL-11 | Call links + waiting room/approve join | Yes | M10 | todo |
| CALL-12 | Background noise suppression | Yes (announcement) | M10 | verify — local noise_suppression media flag persisted/evented; DSP pending |
| CALL-13 | Missed call notifications | Yes | M10 | verify — local timeout->missed lifecycle + list_missed_calls; OS notification pending M12 |
| CALL-14 | E2EE calls (SRTP/WebRTC) | Yes | M10 | verify — SRTP checked against RFC 3711; DTLS and network pending |
| CALL-15 | Call permission handling (camera/mic via portal) | Yes | M10/M12 | verify — permission contract implemented; microphone only through the sound server, camera and screen portals pending |
| CALL-16 | Emergency number calling | No (web) | N/A | n/a |
| CALL-17 | Call waiting / switch between calls? | Verify | M10 | verify |

### CONTACT — Contacts, profiles, blocking

| ID | Feature | WhatsApp Web | Target | Status |
|---|---|---|---|---|
| CONTACT-01 | Contact list sync/display | Yes | M6 | verify — local contact CRUD/list/search (F1); live sync pending #9 |
| CONTACT-02 | Add/save contact | Verify | M7 | verify — local save/validation + blocked preservation implemented (F1) |
| CONTACT-03 | Contact info panel (about, phone, media, links, docs) | Yes | M7 | todo |
| CONTACT-04 | View profile photo / about / phone number | Yes | M7 | todo |
| CONTACT-05 | Edit own profile (name, about, photo) | Verify | M12 | verify |
| CONTACT-06 | Blocked contacts list | Yes | M7 | verify — local block/unblock/list/blocked flag persistence (F1) |
| CONTACT-07 | Business profile view (category, hours, address, website) | Yes | M11 | verify — local profile fields/away/verified + WABinary node; UI panel pending |
| CONTACT-08 | Favorite contacts / stars | Verify (mobile Lists) | M7 | verify |
| CONTACT-09 | Contact QR/share contact | Verify | M8 | verify |
| CONTACT-10 | Labels/notes on contacts (business?) | Verify | M11 | verify — local label CRUD + chat assignment; contact notes pending |
| CONTACT-11 | Contact suggestions/recent | Yes | M6 | todo |

### SEARCH — Search and navigation

| ID | Feature | WhatsApp Web | Target | Status |
|---|---|---|---|---|
| SEARCH-01 | Search chats/contacts | Yes | M6 | verify — UI demo local search with Ctrl+K, no-results and generation cancellation; protocol data pending M6 |
| SEARCH-02 | Search messages globally, filters (media/docs/links) | Yes | M7 | todo |
| SEARCH-03 | Search inside current chat | Yes | M7 | todo |
| SEARCH-04 | Jump to message from result/pinned banner | Yes | M7 | todo |
| SEARCH-05 | Keyboard shortcuts: new chat, new group, search, next/prev chat, archive, mute, settings, emoji | Yes | M12 | verify — UI demo local subset (Ctrl+K search, next/prev chat, Esc); remaining shortcuts pending M12 |
| SEARCH-06 | Deep links: wa.me, whatsapp://, chat/group/channel links, share text | Yes | M12 | todo |
| SEARCH-07 | Unread count badge / favicon count | Yes | M12 | todo |
| SEARCH-08 | Back/forward navigation between chats | Yes | M12 | todo |
| SEARCH-09 | Recent emoji/sticker memory | Yes | M12 | todo |
| SEARCH-10 | Global command/shortcut sheet | Verify | M12 | verify |

### SETTINGS — Settings, privacy, preferences

| ID | Feature | WhatsApp Web | Target | Status |
|---|---|---|---|---|
| SETTINGS-01 | Profile settings | Yes | M12 | todo |
| SETTINGS-02 | Theme: light/dark/system | Yes | M12 | verify — local settings theme + follow-system resolution; UI settings panel pending |
| SETTINGS-03 | Language selection / i18n | Yes | M12 | verify — 7 locales + auto resolution/translations in wadesk; UI wiring pending |
| SETTINGS-04 | Chat wallpaper/theme settings | Verify | M12 | verify |
| SETTINGS-05 | Notification settings: sounds, previews, desktop | Yes | M12 | todo |
| SETTINGS-06 | Privacy: last seen/online/profile photo/about/status/read receipts | Yes (mirrored/limited) | M12 | todo |
| SETTINGS-07 | Blocked contacts management | Yes | M7 | todo |
| SETTINGS-08 | Default message timer (disappearing) | Yes | M7 | todo |
| SETTINGS-09 | Linked devices management/logout | Yes | M12 | todo |
| SETTINGS-10 | Help / About / version | Yes | M12 | todo |
| SETTINGS-11 | Screen lock (WhatsApp Web) | Verify/rollout | M12 | verify |
| SETTINGS-12 | Storage/cache manager, clear cache | Yes/verify | M12 | todo |
| SETTINGS-13 | Advanced privacy (IP protection/block unknown accounts?) | Verify | M12 | verify |
| SETTINGS-14 | Proxy settings | WhatSie/browser | M12 | verify — local validation/redaction + `settings --set proxy=...` + vault file for credentials (F3/F5); transport proxy wiring pending |
| SETTINGS-15 | Chat history sync/settings | Yes (limited Web) | M12 | verify |
| SETTINGS-16 | Keep messages/kept folder settings | Yes | M7 | todo |
| SETTINGS-17 | Autostart/minimize-to-tray | WhatSie WS-05 | M12 | verify — local settings + autostart file writer/remover; native tray wiring pending |
| SETTINGS-18 | App lock passcode | WhatSie WS-12 | M12 | verify — PBKDF2-HMAC-SHA256 hash/verify + lock contract implemented; lock UI wiring pending |
| SETTINGS-19 | Privacy blur | WhatSie WS-13 | M12 | verify — local privacy_blur setting persisted; UI blur rendering pending |
| SETTINGS-20 | Spell check settings/languages | WhatSie WS-11 | M12 | verify — local language allow-list/max 3 validation + setting; spell engine pending |
| SETTINGS-21 | Permissions UI (camera/mic/location) | WhatSie WS-14 | M12 | verify — M10 permission contract/gating; OS portal UI pending |
| SETTINGS-22 | Multi-account profiles | WhatSie WS-04 | M12 | verify — profile path validation + lock file seam; CLI --profile wiring pending |

### BUSINESS — Business features

| ID | Feature | WhatsApp Web | Target | Status |
|---|---|---|---|---|
| BIZ-01 | Business profile/category/description/hours/address | Yes | M11 | verify — local profile validation/store/WABinary node implemented; live pending #9 |
| BIZ-02 | Catalog: browse products, share product | Yes | M11 | verify — local product store/lifecycle/published filter/share text + node; live pending |
| BIZ-03 | Quick replies | Verify | M11 | verify — local CRUD/cap 50/shortcut validation/expand implemented |
| BIZ-04 | Labels (business chats) | Verify | M11 | verify — local label CRUD/cap 20/color validation/chat assign-unassign implemented |
| BIZ-05 | Away/automated messages | Verify (mobile-managed) | M11 | verify — local away message enable/disable validation; mobile-managed automation pending |
| BIZ-06 | Verified badge display | Yes | M11 | verify — local verified flag + profile node; visual badge UI pending M12 |
| BIZ-07 | Catalog/order/cart messages | Verify | M11 | verify — local cart totals/order lifecycle/store + product share text; live cart messaging pending |
| BIZ-08 | WhatsApp Flows with businesses | No (linked devices unsupported) | N/A | n/a |
| BIZ-09 | Business API / Cloud API | Out of scope (different protocol) | N/A | n/a |
| BIZ-10 | Payments | Regional/limited; verify | M11 | verify — no payment processing; regional payment flow remains external/verify |

### NET — Protocol and sync capabilities (cross-cutting)

| ID | Feature | WhatsApp Web | Target | Status |
|---|---|---|---|---|
| NET-01 | Multi-device Signal sessions (prekey bundles, ratchet) | Yes | M4 | todo |
| NET-02 | Sender keys for groups | Yes | M4/M7 | verify — classic sender keys (AES-CBC/HMAC + XEdDSA, skipped window) implemented; live pending |
| NET-03 | App state sync (contacts, pins, mutes, archive, labels) | Yes | M4/M7 | verify — local mutation wire/LWW/duplicate/conflict store implemented; live server pending #9 |
| NET-04 | History sync (on link, recent chats) | Yes | M7 | verify — batch wire/idempotent apply + notification envelope implemented; live server pending #9 |
| NET-05 | Push notifications / wake? | Web uses live WS | M12 | todo |
| NET-06 | Reconnect/backoff/offline handling | Yes | M5 | verify — back-off and resume with saved keys, tested over a local TLS connection with cuts; live pending #9 |
| NET-07 | Typing/chatstate/presence markers | Yes | M6 | todo |
| NET-08 | Receipts (delivered/read/played) and retry receipts | Yes | M4/M6 | todo |
| NET-09 | Message history/DB encryption at rest | Client concern | M13 | verify — encrypted secret vault file (F3) for credentials; SQLite history at-rest encryption still pending |
| NET-10 | Proxy/TLS validation/certificate pinning options | WhatSie/browser | M12/M13 | verify — HTTP and SOCKS5 proxies with password, TLS validated through them (11 checks); certificate of WhatsApp's own handshake pinned to its root key |
| NET-11 | Media upload/download/CDN endpoints | Yes | M8 | verify — local mock CDN upload/download manager + descriptors; live endpoints pending #9 |
| NET-12 | Call signaling and WebRTC transport | Yes | M10 | verify — signaling nodes, SDP, call keys and media packets; no live transport |
| NET-13 | Status/Channels/Communities/Newsletter sync | Yes | M9 | verify — local schema v6/store/view-event core; live server sync pending #9 |
| NET-14 | Prekey management, device identity, registration | Yes | M4/M5 | verify — registration and 30 one-time keys handed over at the first link, tested locally; live pending #9 |
| NET-15 | App state recovery after reinstall | Yes | M7 | todo |
| NET-16 | Group call signaling/screen share | Yes | M10 | verify — local group call participants/signaling/screen-share state; live pending |

### UX — Desktop UX and platform

| ID | Feature | WhatsApp Web | Target | Status |
|---|---|---|---|---|
| UX-01 | Native desktop window and menus | WhatSie | M12 | verify — native window, menus and dialogs on Linux; Windows pending |
| UX-02 | Native notifications with avatars/preview | WhatSie WS-01 | M12 | verify — wired on Linux through the desktop's own service, with picture, text preview, do-not-disturb and withdrawal when read; Windows pending |
| UX-03 | Tray icon, unread badge, DND/mute | WhatSie WS-02 | M12 | verify — tray with unread mark, do-not-disturb and quit wired on Linux; Windows pending |
| UX-04 | Dock/taskbar unread badge | WhatSie WS-03 | M12 | verify — counter in the window title, tray and launcher (Unity signal) on Linux; Windows pending |
| UX-05 | Light/dark/follow-system themes | WhatSie WS-06 | M12 | verify — four themes and follow-system wired in the UI (COSMIC/GTK/KDE files, polled); Windows pending |
| UX-06 | Zoom/interface scaling/HiDPI | WhatSie WS-10 | M12 | verify — zoom 50–200 wired in settings and Ctrl +/−/0, text redrawn at that size; Windows pending |
| UX-07 | Smooth scrolling/refresh rate option | WhatSie WS-10 | M12 | todo |
| UX-08 | Drag-and-drop/paste attachments | WhatSie WS-09 | M8/M12 | verify — pasting a copied file works; drop is not offered by the toolkit |
| UX-09 | Downloads manager | WhatSie WS-08 | M8/M12 | verify — local download manager records/cache bounds; UI panel M12 |
| UX-10 | Media viewer/lightbox/zoom | WhatsApp Web | M8 | verify — local preview of cached PDF, PNG, JPEG and text with pages, zoom and save a copy; voice messages play; video pending |
| UX-11 | Full-screen call UI/PiP? | WhatSie/Web | M10/M12 | verify — local call screen over the `wacall` lifecycle; no media or PiP |
| UX-12 | Fullscreen exit hint | WhatSie WS-20 | M12 | todo |
| UX-13 | Keyboard navigation/accessibility/screen reader | WhatsApp Web/verify | M12 | verify — keyboard, focus, names, target size and contrast audited; screen readers work on Linux (read back with Orca and AT-SPI); Windows pending |
| UX-14 | RTL and localization | WhatsApp Web | M12 | verify — every screen in 7 languages; right-to-left text with joined letters; translations not reviewed by native speakers |
| UX-15 | Crash reporting/diagnostics (no private content) | WhatSie WS-18 | M13 | verify — privacy-safe diagnose + sanitized crash ring buffer/bug-report JSON (F4); OS crash capture pending |
| UX-16 | Single instance/multi-profile | WhatSie WS-04 | M12 | verify — local profile dirs + OS file lock contention tested; CLI `--profile` wiring pending |
| UX-17 | Autostart/start minimized | WhatSie WS-05 | M12 | verify — local autostart .desktop writer/remover + start_minimized setting; OS registration wiring pending |
| UX-18 | Link routing (`whatsapp:`, wa.me) | WhatSie WS-16 | M12 | verify — local deep-link parser for wa.me/send/group/channel; OS handler registration pending |
| UX-19 | Offline/reconnecting UI | WhatsApp Web | M12 | todo |
| UX-20 | Update check / release channel | Native | M13 | verify — offline update manifest compare + `update-check` CLI + checklist/asset verifier (F4/F5); network fetch pending |

## 4. Known WhatsApp Web limitations / not on linked devices

Documented or repeatedly reported; verify each before investing:

- Primary account registration and phone-number ownership flows are mobile-only.
- Custom **Lists** (chat folders) are Android/iPhone only; Web only exposes limited filters (All/Unread/Favorites/Groups, rollout-dependent).
- **Broadcast lists** cannot be created/viewed on linked devices (whatsmeow also notes broadcast-list sending is unsupported on Web).
- **WhatsApp Flows** with businesses are not supported on linked devices.
- **Live location** viewing on linked devices is reported unsupported by some docs; other docs claim linked-device support — mark `verify`.
- **Chat lock** requires the secret code to be created on the phone; Web locks use that code/folder.
- **Payments** and some business/catalog features are regional/rollout-limited.
- **Web calling** is gradual (announced 2026-07-28) and browser/OS dependent (Chrome, Edge, Safari, Firefox; Windows/Linux/macOS supported per Help Center).
- **Emergency numbers** cannot be called from Web.
- Account inactivity: phone must be opened at least every 14 days or linked devices log out; linked device disconnects after 30 days of inactivity (server policy).
- Media/document limits and PDF editing integration can vary by rollout/browser.

## 5. Implementation order (depends on protocol milestones)

1. **M1–M6 (MVP):** AUTH-01/02/03/04/07/09/10/11/14, CHAT-01/02/03/08/15/28/29, MSG-01/03–15, NET-01/03(initial)/06/07/08/14, CONTACT-01/11, SEARCH-01, MEDIA-09? (no: media in M8) — 1:1 text, receipts, reactions, replies, formatting, reconnect.
2. **M7 groups & sync:** CHAT-04–07/09–13/16–27, MSG-02/08/13/16/18/24/26/27/31/33, GROUP-01–16/25/26, NET-02/04/15, SEARCH-02/03/04, CONTACT-02/03/06.
3. **M8 media:** MEDIA-01–22, MSG-20? (events M9), MSG-21–23/25/32, CONTACT-04/09, UX-08–10.
4. **M9 social:** MSG-19/20, GROUP-17–24, STATUS-01–09, CHANNEL-01–12, NET-13.
5. **M10 calls:** CALL-01–15, CALL-17, GROUP-23, NET-12/16, UX-11.
6. **M11 business:** BIZ-01–07/10, CONTACT-07/10, MSG-29, MSG-30 verify.
7. **M12 desktop UX (WhatSie parity):** WS-01–22, AUTH-05/06/12/13/15, CHAT-25, SETTINGS-01–22, SEARCH-05–10, UX-01–07/11–14/16–19, CONTACT-05.
8. **M13 hardening/deploy/packaging:** MEDIA limits, CHAT-26/27, NET-09/10, UX-15/20, packaging/release/benchmarks/perf/security audit.

## 6. Recon continuation plan (own account only)

When the owner authorizes live reconnaissance on their own test account (`ZA_LIVE=1`):

1. Link the test device via QR and pairing code; record protocol trace with redaction (no keys/messages in logs).
2. Walk the checklist domain by domain on `web.whatsapp.com` and update each `verify` row to `yes`/`no` with platform/date.
3. Capture UI screenshots locally (never commit private content) and turn them into acceptance criteria per feature ID.
4. Keep this file as the single source of truth; mark status `todo → in-progress → done` as milestones land.

Sources (retrieved 2026-12-30):
- https://faq.whatsapp.com/668538004658079 (About WhatsApp Web)
- https://faq.whatsapp.com/378279804439436 (About linked devices)
- https://faq.whatsapp.com/1317564962315842 (How to link a device)
- https://faq.whatsapp.com/2092488194268012 (About WhatsApp Web calling)
- https://faq.whatsapp.com/1153602608602452 (How to make a voice call)
- https://faq.whatsapp.com/495856382464992 (About communities)
- https://faq.whatsapp.com/general/chats/about-disappearing-messages
- https://faq.whatsapp.com/294619079641794 (How to pin a message)
- https://faq.whatsapp.com/728928448599090 (About kept messages)
- https://faq.whatsapp.com/630432792316720 (Channels)
- https://faq.whatsapp.com/1170535238421230 (Status and Channels privacy)
- https://about.fb.com/news/2026/07/whatsapp-web-calling-new-features/
- https://github.com/keshavbhatt/whatsie (README, 6.1.1 metainfo)
- https://github.com/tulir/whatsmeow (README feature list)
- https://www.whatsapp.com/groups
