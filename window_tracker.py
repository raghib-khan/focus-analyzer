import pygetwindow as gw

class ActiveWindowTracker:
    def get_active_window_title(self):
        try:
            window = gw.getActiveWindow()
            if window:
                return window.title.lower()
        except:
            pass
        return ""