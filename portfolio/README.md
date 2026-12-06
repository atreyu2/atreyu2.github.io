# Cybersecurity portfolio

This preview is isolated under /portfolio so the current homepage is unchanged. It uses plain HTML, CSS and JavaScript and requires no build dependencies or paid hosting.

## Connect public accounts

Edit config.json with public HTTPS links. For Medium use https://medium.com/@USERNAME and optionally https://medium.com/feed/@USERNAME. LinkedIn, TryHackMe, Hack The Box and certification verification links do not require credentials. Set resume to a public PDF only after checking that it contains no private information.

GitHub repositories load on page open using the public API. The refresh workflow saves fallback GitHub data and Medium RSS articles every six hours after it is merged into the default branch and Actions are enabled. TryHackMe and HTB display profile links; numerical rankings are not automated yet. No rankings are fabricated.

## Preview and publish

Download this folder, run python3 -m http.server 8000 from its parent, and open http://localhost:8000/portfolio/. Or merge the review branch and configure GitHub Pages to publish from main/root (or adapt to an existing deployment workflow). If the existing Pages site publishes the root directory, the new page will be at https://atreyu2.github.io/portfolio/. Confirm existing Pages settings before switching anything. Run the Refresh public portfolio feeds workflow manually once after adding Medium.

Note: GitHub Pages branch builds are not triggered by commits made with the default Actions token in all configurations. If using branch-based Pages publishing, a refreshed Medium snapshot may require a manual Pages rebuild or a dedicated Pages deployment workflow. The live GitHub section is unaffected. No paid token is required.

## Security

Only public repositories are requested. Forks, archived repositories and selected personal/test repos are omitted from the live list. External text is rendered as text, not HTML. No private tokens are shipped to the browser.
