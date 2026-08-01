"""
focus_logic.py
----------------
The Focus Decision Engine.

Combines the result of face detection with the active window/tab title
and the user-defined distraction rules (loaded from config.json) to
classify the current moment as one of: "Focused", "Distracted", "Idle".

Decision table:

    Face detected?  |  Active window          |  Result
    ----------------|--------------------------|-----------
    No               |  (any)                   |  Idle
    Yes              |  matches distracting site|  Distracted
    Yes              |  otherwise                |  Focused
"""


class FocusEngine:
    def __init__(self, config: dict):
        self.distracting_sites = []
        self._distracting_keywords = []
        self.productive_keywords = []
        self.update_config(config)

    def update_config(self, config: dict):
        """Reload distraction rules from a (possibly updated) config dict."""
        self.distracting_sites = [
            s.strip().lower() for s in config.get("distracting_sites", []) if s.strip()
        ]
        self.productive_keywords = [
            s.strip().lower() for s in config.get("productive_keywords", []) if s.strip()
        ]
        # Real OS window/tab titles (e.g. "Cat video - YouTube - Google Chrome")
        # almost never contain the literal domain the user typed ("youtube.com").
        # So for every configured site we also derive its bare "name" keyword
        # (the label before the first dot: "youtube.com" -> "youtube") and match
        # on either form, so "youtube.com" typed by the user still matches
        # real-world window titles.
        self._distracting_keywords = []
        for site in self.distracting_sites:
            self._distracting_keywords.append(site)
            bare = site.split(".")[0].strip()
            if bare and bare not in self._distracting_keywords:
                self._distracting_keywords.append(bare)

    def is_distracting(self, window_title: str) -> bool:
        """True if the given window title matches a user-defined distracting site."""
        if not window_title:
            return False
        title = window_title.lower()

        # A productive keyword match always wins, even if a distracting
        # substring also happens to appear (e.g. a title containing a
        # work-related keyword the user whitelisted).
        if self.productive_keywords and any(k in title for k in self.productive_keywords):
            return False

        return any(keyword in title for keyword in self._distracting_keywords)

    def classify(self, face_detected: bool, window_title: str) -> str:
        """Apply the decision table above and return the current status string."""
        if not face_detected:
            return "Idle"
        if self.is_distracting(window_title):
            return "Distracted"
        return "Focused"
