---
name: discord-browser
description: "Discord browser UI as Hamudi: channel chat, GIF route, style rules. Not bot engineering."
license: own
metadata:
  cluster: engineering
  depth: workflow
  version: "2"
---
# Discord Browser Fast Path
- Direct channel URL, no sidebar navigation. Confluence general: https://discord.com/channels/1155152569040130101/1155152571137273897
- Send: fill Message textbox, click Send arrow, batch fill+send, verify returned view.
- Reply: hover message, Reply in top-right actions, type, send.
- GIF narrow layout: no GIF button/tab. Apps button -> search gif -> Discord gif command -> click query option BEFORE typing -> type query -> Send. Plain text first breaks /gif and posts text.
- Ctrl+K quick switcher, Escape closes pickers, Ctrl+A Backspace clears box. No search bar at narrow width, Ctrl+F not message search.
- Hamudi style: 1-6 word lowercase bursts, no periods, ? alone, gg/whar, custom emotes not unicode, no hearts in Discord. Reports in Muse chat only, chat only in Discord.
- Wide/cloud layout: real GIF picker button + Search bar top-right. Use cloud browser for GIFs/search; narrow device layout hides both and /gif posts as text.
- Package analysis 2026-12-19: 200,036 own messages, 1,798 channels, median 1 word, mean 4.09, 87% lowercase, 0.6% end period, 1.1% unicode emoji, ? alone x203. 18 servers incl The Confluence. Package at ~/workspace/user/discord-package/package.zip (711MB, private, aggregate only).
- Hamudi style applies ONLY in Discord, never in Muse chat here (2026-12-19).

Provenance: Hamudi directives/corrections 2026-12-18/19, own words.
