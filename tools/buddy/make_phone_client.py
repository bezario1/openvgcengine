#!/usr/bin/env python3
"""Writes phone.html into the Buddy's Showdown server, for playing it from a phone.

Showdown's own test client (testclient-old.html, pinned below) with every file it loads taken
from play.pokemonshowdown.com, which hosts the built client, so nothing is built here. The page
is served by the Buddy's server on port 8000 and connects back to it: open
  https://<host>/phone.html?~~<host>:443
The psim.us link can't be used from a Codespace: the encoded host is over DNS's 63-character limit.
"""
import re
import sys
import urllib.request
from pathlib import Path

PIN = "52f70ab0e2128e16c816c9287e6be89f78accf86"
SRC = f"https://raw.githubusercontent.com/smogon/pokemon-showdown-client/{PIN}/play.pokemonshowdown.com/testclient-old.html"
CDN = "https://play.pokemonshowdown.com/"


# The test client signs in through play.pokemonshowdown.com by a copy-and-paste popup. The Buddy's
# server runs with noguestsecurity, which takes any free name without a sign-in, so skip all that.
PATCH = """<script>
// The login server's copy-and-paste popup: never shown (the Buddy's server needs no sign-in).
var buddyAddPopup = App.prototype.addPopup;
App.prototype.addPopup = function (type) {
\tif (type === ProxyPopup) return;
\treturn buddyAddPopup.apply(this, arguments);
};
// No login server: the name is taken straight from the server, and remembered on this phone.
User.prototype.receiveChallstr = function (challstr) {
\tif (!challstr) return;
\tthis.challstr = challstr;
\tthis.loaded = true;
\tapp.topbar.updateUserbar();
\tvar saved = null;
\ttry { saved = localStorage.getItem('buddyName'); } catch (e) {}
\tif (saved) this.rename(saved);
};
User.prototype.rename = function (name) {
\tname = name.replace(/[\\|,;]+/g, '');
\tif (!toUserid(name)) return app.addPopupMessage("Usernames must contain at least one letter.");
\ttry { localStorage.setItem('buddyName', name); } catch (e) {}
\tapp.send('/trn ' + name);
};
</script>
"""


def make(html: str) -> str:
    html = re.sub(r'<script src="\.\./config/testclient-key\.js"></script>\s*', "", html)
    html = html.replace('src="/js/', f'src="{CDN}js/')
    html = re.sub(r'(src|href)="(?!https?:|//|#|data:)([^"]+)"', lambda m: f'{m[1]}="{CDN}{m[2]}"', html)
    anchor = "<script>\n\t\t\twindow.onload"
    if anchor not in html:
        sys.exit("make_phone_client: the test client's start script moved; check the pin")
    html = html.replace(anchor, PATCH + anchor, 1)
    return html.replace("<title>Showdown!</title>", "<title>Buddy Showdown</title>")


def main() -> None:
    dest = Path(sys.argv[1] if len(sys.argv) > 1 else "trainer/runs/buddy_server") / "server/static/phone.html"
    with urllib.request.urlopen(SRC, timeout=30) as r:
        html = r.read().decode("utf-8")
    out = make(html)
    left = re.findall(r'(?:src|href)="(?!https?:|//|#|data:)[^"]+"', out)
    if left:
        sys.exit(f"make_phone_client: relative links left: {left[:5]}")
    dest.write_text(out, encoding="utf-8")
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
