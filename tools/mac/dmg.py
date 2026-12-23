# How the Mac disk image looks. Used by tools/package.sh through dmgbuild.
app = defines["app"]  # noqa: F821
files = [app]
symlinks = {"Applications": "/Applications"}
background = "icon/dmg.png"  # dmg@2x.png is picked up for Retina screens
badge_icon = None
icon = defines["icon"]  # noqa: F821
window_rect = ((240, 160), (640, 420))
default_view = "icon-view"
show_toolbar = show_sidebar = show_status_bar = show_pathbar = show_tab_view = False
icon_size = 128
text_size = 13
icon_locations = {"Bloodlet.app": (160, 205), "Applications": (480, 205)}
format = "UDZO"
