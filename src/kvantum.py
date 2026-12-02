"""Kvantum theme generator (<slug>.kvconfig + <slug>.svg)."""
import os

from geom import (Atlas, Layer, chamfer_frame_layers, chamfer_rect, clip_poly, emit_layers_clipped,
                  frame_svg_pieces, slice_rects, svg_doc, fmt, SQ2, GradientBank)
from palettes import rgba

STATES = ("normal", "focused", "pressed", "toggled", "disabled")


def kv_frame(p, atlas, name, c, k, fill, fop, border, bop, bw=1.0, sides=("top", "right", "bottom", "left"),
             band=None, cuts=None, interior=True, mid=None):
    mid = mid or max(c, 4)
    W = H = 2 * c + mid
    ox, oy = atlas.place(W, H)
    cuts = cuts if cuts is not None else ({cc: k for cc in p["cuts"]} if k else {})
    layers = chamfer_frame_layers(ox, oy, W, H, cuts, fill, fop, border, bop, bw, sides)
    if band:
        col, side, th = band
        r = {"top": (ox, oy, ox + W, oy + th), "bottom": (ox, oy + H - th, ox + W, oy + H)}[side]
        poly = clip_poly(chamfer_rect(ox, oy, W, H, cuts), r)
        layers.append(Layer([poly], col, 1.0))
    rects = slice_rects(ox, oy, c, c, c, c, mid, mid)

    def nm(piece):
        return name if piece == "center" else name + "-" + piece
    skip = () if interior else ("center",)
    return frame_svg_pieces(name, layers, rects, name_map=nm, skip=skip)


def kv_element(atlas, eid, w, h, inner):
    ox, oy = atlas.place(w, h)
    return ('<g id="%s"><rect x="%s" y="%s" width="%s" height="%s" fill="#000" fill-opacity="0"/>'
            '<g transform="translate(%s,%s)">%s</g></g>' % (eid, fmt(ox), fmt(oy), fmt(w), fmt(h), fmt(ox), fmt(oy), inner))


def _poly(pts, fill, op=1.0):
    return '<path d="M%s Z" fill="%s"%s/>' % (" L".join("%s,%s" % (fmt(x), fmt(y)) for x, y in pts), fill,
                                              (' fill-opacity="%s"' % fmt(op)) if op < 1 else "")


def _ring(outer, inner, fill, op=1.0):
    d = "M%s Z M%s Z" % (" L".join("%s,%s" % (fmt(x), fmt(y)) for x, y in outer),
                         " L".join("%s,%s" % (fmt(x), fmt(y)) for x, y in inner))
    return '<path d="%s" fill="%s" fill-rule="evenodd"%s/>' % (d, fill, (' fill-opacity="%s"' % fmt(op)) if op < 1 else "")


def _stroke(d, col, w=2.0, op=1.0):
    return '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="square" stroke-linejoin="miter"%s/>' % (
        d, col, fmt(w), (' stroke-opacity="%s"' % fmt(op)) if op < 1 else "")


def build_svg(p):
    a = Atlas(1600, pad=6)
    P, S, T, V = p["primary"], p["secondary"], p["text"], p["void"]
    L = p["line"]
    out = []

    def states(name, c, k, spec, **kw):
        for st in STATES:
            fill, fop, border, bop, bw = spec[st]
            out.extend(kv_frame(p, a, "%s-%s" % (name, st), c, k, fill, fop, border, bop, bw, **kw))

    states("button", 4, 3, {
        "normal": (p["surface"], 0.95, L, 1.0, 1.0),
        "focused": (p["surface2"], 1.0, P, 1.0, 1.0),
        "pressed": (P, 0.35, P, 1.0, 1.2),
        "toggled": (P, 0.25, P, 1.0, 1.0),
        "disabled": (p["surface"], 0.5, L, 0.5, 1.0)})
    states("tbutton", 4, 3, {
        "normal": (None, 0, None, 0, 1.0),
        "focused": (P, 0.14, P, 0.6, 1.0),
        "pressed": (P, 0.32, P, 1.0, 1.0),
        "toggled": (P, 0.22, P, 0.8, 1.0),
        "disabled": (None, 0, None, 0, 1.0)})
    states("lineedit", 4, 3, {
        "normal": (p["base"], 0.95, L, 1.0, 1.0),
        "focused": (p["base"], 1.0, P, 1.0, 1.4),
        "pressed": (p["base"], 1.0, P, 1.0, 1.4),
        "toggled": (p["base"], 1.0, P, 1.0, 1.4),
        "disabled": (p["base"], 0.5, L, 0.5, 1.0)})
    states("spin", 3, 0, {
        "normal": (None, 0, None, 0, 1.0),
        "focused": (P, 0.18, None, 0, 1.0),
        "pressed": (P, 0.35, None, 0, 1.0),
        "toggled": (P, 0.25, None, 0, 1.0),
        "disabled": (None, 0, None, 0, 1.0)})
    states("itemview", 3, 2, {
        "normal": (None, 0, None, 0, 1.0),
        "focused": (P, 0.12, P, 0.45, 1.0),
        "pressed": (P, 0.30, P, 0.9, 1.0),
        "toggled": (P, 0.26, P, 0.9, 1.0),
        "disabled": (None, 0, None, 0, 1.0)})
    states("menuitem", 3, 2, {
        "normal": (None, 0, None, 0, 1.0),
        "focused": (P, 0.22, P, 0.7, 1.0),
        "pressed": (P, 0.32, P, 0.9, 1.0),
        "toggled": (P, 0.22, P, 0.7, 1.0),
        "disabled": (None, 0, None, 0, 1.0)})
    states("menubaritem", 3, 2, {
        "normal": (None, 0, None, 0, 1.0),
        "focused": (P, 0.18, P, 0.6, 1.0),
        "pressed": (P, 0.32, P, 1.0, 1.0),
        "toggled": (P, 0.28, P, 0.9, 1.0),
        "disabled": (None, 0, None, 0, 1.0)})
    states("header", 3, 0, {
        "normal": (p["surface"], 1.0, L, 1.0, 1.0),
        "focused": (p["surface2"], 1.0, L, 1.0, 1.0),
        "pressed": (P, 0.25, L, 1.0, 1.0),
        "toggled": (p["surface"], 1.0, L, 1.0, 1.0),
        "disabled": (p["surface"], 0.5, L, 0.5, 1.0)}, sides=("right", "bottom"))
    # tabs (active tab = toggled) with a neon top band
    for st, spec in {"normal": (None, 0, None, 0), "focused": (T, 0.06, L, 0.8),
                     "pressed": (P, 0.2, P, 0.8), "toggled": (P, 0.18, P, 1.0),
                     "disabled": (None, 0, None, 0)}.items():
        out.extend(kv_frame(p, a, "tab-" + st, 4, 3, spec[0], spec[1], spec[2], spec[3], 1.0,
                            band=(P, "top", 2.5) if st == "toggled" else None))
    out.extend(kv_frame(p, a, "tabframe-normal", 4, 0, p["bg"], 0.35, L, 1.0, 1.0))
    out.extend(kv_frame(p, a, "common-normal", 3, 2, None, 0, L, 1.0, 1.0, interior=False))
    out.extend(kv_frame(p, a, "group-normal", 4, 3, T, 0.02, L, 0.9, 1.0))
    out.extend(kv_frame(p, a, "focus-normal", 2, 0, None, 0, S, 1.0, 1.0, interior=False))
    # PE_FrameFocusRect looks the frame up without a state suffix (focus-top ...)
    out.extend(kv_frame(p, a, "focus", 2, 0, None, 0, S, 1.0, 1.0, interior=False))
    out.extend(kv_frame(p, a, "menu-normal", 6, 4, V, 0.97, P, 0.95, 1.2))
    out.extend(kv_frame(p, a, "tooltip-normal", 5, 4, V, 0.97, S, 0.95, 1.0))
    out.extend(kv_frame(p, a, "progress-normal", 2, 0, L, 0.55, None, 0, 1.0))
    out.extend(kv_frame(p, a, "progress-disabled", 2, 0, L, 0.3, None, 0, 1.0))
    out.extend(kv_frame(p, a, "progress-pattern-normal", 2, 0, P, 1.0, None, 0, 1.0))
    out.extend(kv_frame(p, a, "progress-pattern-disabled", 2, 0, p["text_faint"], 1.0, None, 0, 1.0))
    out.extend(kv_frame(p, a, "slider-normal", 2, 0, L, 0.85, None, 0, 1.0))
    out.extend(kv_frame(p, a, "slider-focused", 2, 0, L, 1.0, None, 0, 1.0))
    out.extend(kv_frame(p, a, "slider-disabled", 2, 0, L, 0.4, None, 0, 1.0))
    out.extend(kv_frame(p, a, "slider-toggled", 2, 0, P, 1.0, None, 0, 1.0))
    for st, (col, op) in {"normal": (P, 0.55), "focused": (P, 0.85), "pressed": (p["primary_hi"], 1.0),
                          "toggled": (P, 0.85), "disabled": (L, 0.5)}.items():
        out.extend(kv_frame(p, a, "scrollbarslider-" + st, 2, 0, col, op, None, 0, 1.0))
    out.extend(kv_frame(p, a, "scrollbargroove-normal", 2, 0, L, 0.22, None, 0, 1.0))
    out.extend(kv_frame(p, a, "scrollbargroove-focused", 2, 0, L, 0.35, None, 0, 1.0))
    out.extend(kv_frame(p, a, "dock-normal", 2, 0, V, 0.6, None, 0, 1.0))
    out.extend(kv_frame(p, a, "titlebar-normal", 2, 0, p["bg"], 1.0, None, 0, 1.0))
    out.extend(kv_frame(p, a, "titlebar-focused", 2, 0, V, 1.0, P, 1.0, 1.0, sides=("bottom",)))
    out.extend(kv_frame(p, a, "splitter-normal", 1, 0, None, 0, None, 0, 1.0))

    # window background gradient (interior only)
    bank = GradientBank("kw")
    wx, wy = a.place(64, 64)
    gid = bank.linear(0, 0, 0, 1, [(0, p["bg"], 1), (1, p["void"], 1)])
    out.append('<rect id="window-normal" x="%s" y="%s" width="64" height="64" fill="url(#%s)"/>' % (fmt(wx), fmt(wy), gid))
    wx, wy = a.place(64, 64)
    gid = bank.linear(0, 0, 0, 1, [(0, p["bg"], 1), (1, p["void"], 1)])
    out.append('<rect id="window-normal-inactive" x="%s" y="%s" width="64" height="64" fill="url(#%s)"/>' % (fmt(wx), fmt(wy), gid))

    # ---- indicators
    def chevron(dirn, col, op=1.0):
        pts = {"down": "M3,6 L8,11 L13,6", "up": "M3,10 L8,5 L13,10",
               "left": "M10,3 L5,8 L10,13", "right": "M6,3 L11,8 L6,13"}[dirn]
        return _stroke(pts, col, 2.0, op)
    arrow_cols = {"normal": (T, 1.0), "focused": (p["primary_hi"], 1.0), "pressed": (T, 1.0),
                  "toggled": (P, 1.0), "disabled": (p["text_faint"], 0.7)}
    for d in ("up", "down", "left", "right"):
        for st, (col, op) in arrow_cols.items():
            out.append(kv_element(a, "arrow-%s-%s" % (d, st), 16, 16, chevron(d, col, op)))
    # tree expanders use <indicator>-plus-<state> (collapsed) / -minus- (expanded):
    # draw them as chevrons so tree views match the rest of the theme
    for st, (col, op) in arrow_cols.items():
        out.append(kv_element(a, "arrow-plus-%s" % st, 16, 16, chevron("right", col, op)))
        out.append(kv_element(a, "arrow-minus-%s" % st, 16, 16, chevron("down", col, op)))
    # marker on the default push button of a dialog (small accent notch)
    out.append(kv_element(a, "button-default-indicator", 16, 16,
                          '<path d="M16,9 L16,16 L9,16 Z" fill="%s"/>' % S))

    # checkboxes
    box = chamfer_rect(1, 1, 14, 14, {cc: 3 for cc in p["cuts"]})
    from geom import offset_convex
    box_in = offset_convex(box, 1.2)
    box_specs = {"normal": (p["surface"], L, 1.0), "focused": (p["surface2"], P, 1.0),
                 "pressed": (P, P, 1.0), "toggled": (p["surface"], P, 1.0), "disabled": (p["surface"], L, 0.5)}
    for st, (fill, ring, op) in box_specs.items():
        fop = 0.35 if st == "pressed" else 1.0
        base = _poly(box_in, fill, fop * op) + _ring(box, box_in, ring, op)
        out.append(kv_element(a, "checkbox-%s" % st, 16, 16, base))
        out.append(kv_element(a, "checkbox-checked-%s" % st, 16, 16,
                              base + _stroke("M4,8.5 L7,11.5 L12.5,4.5", P if st != "disabled" else p["text_faint"], 2.2)))
        out.append(kv_element(a, "checkbox-tristate-%s" % st, 16, 16,
                              base + '<rect x="4" y="7" width="8" height="2.2" fill="%s"/>' % (P if st != "disabled" else p["text_faint"])))
    # radio buttons (diamonds)
    def diamond(r):
        return [(8, 8 - r), (8 + r, 8), (8, 8 + r), (8 - r, 8)]
    for st, (fill, ring, op) in box_specs.items():
        fop = 0.35 if st == "pressed" else 1.0
        base = _poly(diamond(6.6), fill, fop * op) + _ring(diamond(7.6), diamond(7.6 - 1.3 * SQ2), ring, op)
        out.append(kv_element(a, "radio-%s" % st, 16, 16, base))
        out.append(kv_element(a, "radio-checked-%s" % st, 16, 16,
                              base + _poly(diamond(3.4), P if st != "disabled" else p["text_faint"])))

    # slider handle
    hexo = chamfer_rect(1, 1, 16, 16, {"tl": 4.5, "tr": 4.5, "br": 4.5, "bl": 4.5})
    hexi = offset_convex(hexo, 2.0)
    for st, (fill, fop, ring) in {"normal": (p["bg"], 1.0, P), "focused": (P, 0.35, p["primary_hi"]),
                                  "pressed": (P, 0.6, p["primary_hi"]), "toggled": (p["bg"], 1.0, P),
                                  "disabled": (p["bg"], 1.0, L)}.items():
        out.append(kv_element(a, "slidercursor-%s" % st, 18, 18, _poly(hexi, fill, fop) + _ring(hexo, hexi, ring)))

    # splitter grip, size grip
    for st, col in {"normal": L, "focused": P, "pressed": p["primary_hi"]}.items():
        dots = "".join('<rect x="%s" y="7" width="2" height="2" fill="%s"/>' % (fmt(x), col) for x in (3, 7, 11))
        out.append(kv_element(a, "splitter-grip-%s" % st, 16, 16, dots))
    out.append(kv_element(a, "sizegrip-normal", 16, 16, "".join(
        '<rect x="%s" y="%s" width="2" height="2" fill="%s"/>' % (fmt(x), fmt(y), L)
        for x, y in ((12, 4), (8, 8), (12, 8), (4, 12), (8, 12), (12, 12)))))
    out.append(kv_element(a, "toolbar-handle", 8, 16, "".join(
        '<rect x="3" y="%s" width="2" height="2" fill="%s"/>' % (fmt(y), L) for y in (3, 7, 11))))

    # MDI title buttons
    def mdi_glyph(kind, col):
        if kind == "close":
            return _stroke("M4,4 L12,12 M12,4 L4,12", col)
        if kind == "minimize":
            return _stroke("M3,12 L13,12", col)
        if kind == "maximize":
            return _stroke("M3,3 L13,3 L13,13 L3,13 Z", col)
        if kind == "restore":
            return _stroke("M6,3 L13,3 L13,10 M3,6 L10,6 L10,13 L3,13 Z", col)
        if kind == "shade":
            return _stroke("M3,4 L13,4 M4,12 L8,8 L12,12", col)
        return _stroke("M3,5 L13,5 M3,8 L13,8 M3,11 L13,11", col)
    for kind in ("close", "minimize", "maximize", "restore", "shade", "menu"):
        for st, col in {"normal": T, "focused": P, "pressed": p["primary_hi"], "disabled": p["text_faint"]}.items():
            out.append(kv_element(a, "mdi-%s-%s" % (kind, st), 16, 16, mdi_glyph(kind, col)))
    # tab close buttons
    for st, col in {"normal": p["text_dim"], "focused": P, "pressed": p["primary_hi"], "disabled": p["text_faint"]}.items():
        out.append(kv_element(a, "tab-close-%s" % st, 16, 16, _stroke("M4.5,4.5 L11.5,11.5 M11.5,4.5 L4.5,11.5", col, 1.8)))

    w, h = a.size
    return svg_doc(w, h, out, "".join(bank.defs))


def kvconfig(p):
    P, S, T = p["primary"], p["secondary"], p["text"]
    g = """[%General]
author=CyberDeck Project
comment=__COMMENT__
x11drag=menubar_and_primary_toolbar
alt_mnemonic=true
left_tabs=false
attach_active_tab=false
mirror_doc_tabs=true
group_toolbar_buttons=false
toolbar_item_spacing=1
toolbar_interior_spacing=2
spread_progressbar=true
composite=true
menu_shadow_depth=0
spread_menuitems=false
tooltip_shadow_depth=0
splitter_width=5
scroll_width=10
scroll_min_extent=36
slider_width=4
slider_handle_width=18
slider_handle_length=18
center_toolbar_handle=true
check_size=16
textless_progressbar=false
progressbar_thickness=6
menubar_mouse_tracking=true
toolbutton_style=0
double_click=false
translucent_windows=true
blurring=true
popup_blurring=true
reduce_window_opacity=__KVOP__
reduce_menu_opacity=4
vertical_spin_indicators=false
inline_spin_indicators=true
inline_spin_separator=false
spin_button_width=18
fill_rubberband=false
merge_menubar_with_toolbar=true
small_icon_size=16
large_icon_size=32
button_icon_size=16
toolbar_icon_size=22
combo_as_lineedit=true
animate_states=true
button_contents_shift=false
combo_menu=true
hide_combo_checkboxes=true
combo_focus_rect=false
groupbox_top_label=true
joined_inactive_tabs=false
layout_spacing=6
layout_margin=9
scrollbar_in_view=true
transient_scrollbar=true
transient_groove=true
submenu_overlap=0
tooltip_delay=-1
tree_branch_line=false
dark_titlebar=true
respect_DE=true
no_inactiveness=false
no_window_pattern=false
contrast=1.00
intensity=1.00
saturation=1.20
shadowless_popup=false
opaque=kaffeine,kmplayer,subtitlecomposer,kdenlive,vlc,smplayer,smplayer2,avidemux,avidemux2_qt4,avidemux3_qt4,avidemux3_qt5,kamoso,QtCreator,VirtualBox,VirtualBoxVM,trojita,dragon,digikam,lyx,obs,mpv,haruna,krita,blender,elisa,gwenview,okular,spectacle,qemu-system-x86_64,Gimp,gimp

[GeneralColors]
window.color=__BG__
base.color=__BASE__
alt.base.color=__ALT__
button.color=__SURFACE__
light.color=__SURFACE2__
mid.light.color=__SURFACE__
dark.color=__VOID__
mid.color=__LINE__
highlight.color=__SEL__
inactive.highlight.color=__SELDIM__
text.color=__TEXT__
window.text.color=__TEXT__
button.text.color=__TEXT__
disabled.text.color=__FAINT__
tooltip.base.color=__VOID__
tooltip.text.color=__TEXT__
highlight.text.color=__SELFG__
link.color=__LINK__
link.visited.color=__VISITED__
progress.indicator.text.color=__TEXT__

[Hacks]
transparent_dolphin_view=true
transparent_ktitle_label=true
transparent_menutitle=true
respect_darkness=true
kcapacitybar_as_progressbar=true
force_size_grip=false
iconless_pushbutton=false
iconless_menu=false
disabled_icon_opacity=60
lxqtmainmenu_iconsize=22
normal_default_pushbutton=true
single_top_toolbar=true
tint_on_mouseover=0
no_selection_tint=true
transparent_arrow_button=true
middle_click_scroll=false
blur_translucent=true
centered_forms=false
kinetic_scrolling=false
noninteger_translucency=false
style_vertical_toolbars=false

[PanelButtonCommand]
frame=true
frame.element=button
frame.top=4
frame.bottom=4
frame.left=4
frame.right=4
interior=true
interior.element=button
indicator.size=10
indicator.element=arrow
text.normal.color=__TEXT__
text.focus.color=__PRIMARYHI__
text.press.color=__TEXT__
text.toggle.color=__TEXT__
text.shadow=false
text.margin=1
text.iconspacing=4
text.margin.top=2
text.margin.bottom=2
text.margin.left=6
text.margin.right=6
min_width=+0.3font
min_height=+0.3font

[PanelButtonTool]
inherits=PanelButtonCommand
frame.element=tbutton
interior.element=tbutton
text.normal.color=__TEXT__
text.focus.color=__PRIMARYHI__
text.press.color=__TEXT__
text.toggle.color=__TEXT__

[ToolbarButton]
inherits=PanelButtonTool

[Dock]
inherits=PanelButtonCommand
frame=false
interior=false

[DockTitle]
inherits=PanelButtonCommand
frame=false
interior=true
interior.element=dock
text.focus.color=__TEXT__
text.bold=true

[IndicatorSpinBox]
inherits=PanelButtonCommand
frame=true
frame.element=spin
interior.element=spin
frame.top=3
frame.bottom=3
frame.left=3
frame.right=3
indicator.element=arrow
indicator.size=10

[RadioButton]
inherits=PanelButtonCommand
frame=false
interior.element=radio
text.margin.left=4
text.margin.right=4
text.focus.color=__TEXT__

[CheckBox]
inherits=PanelButtonCommand
frame=false
interior.element=checkbox
text.margin.left=4
text.margin.right=4
text.focus.color=__TEXT__

[Focus]
inherits=PanelButtonCommand
frame=true
frame.element=focus
frame.top=2
frame.bottom=2
frame.left=2
frame.right=2
frame.patternsize=0
interior=false

[GenericFrame]
inherits=PanelButtonCommand
frame=true
interior=false
frame.element=common
interior.element=common
frame.top=3
frame.bottom=3
frame.left=3
frame.right=3

[LineEdit]
inherits=PanelButtonCommand
frame.element=lineedit
interior.element=lineedit
text.focus.color=__TEXT__

[ToolbarLineEdit]
inherits=LineEdit

[DropDownButton]
inherits=PanelButtonCommand
indicator.element=arrow

[IndicatorArrow]
indicator.element=arrow
indicator.size=10

[ToolboxTab]
inherits=PanelButtonCommand

[Tab]
inherits=PanelButtonCommand
interior.element=tab
frame.element=tab
indicator.element=tab
frame.top=4
frame.bottom=4
frame.left=4
frame.right=4
text.margin.left=10
text.margin.right=10
text.normal.color=__TEXTDIM__
text.focus.color=__TEXT__
text.toggle.color=__TEXT__
text.bold=false

[TabFrame]
inherits=PanelButtonCommand
frame.element=tabframe
interior.element=tabframe
frame.top=4
frame.bottom=4
frame.left=4
frame.right=4

[TreeExpander]
inherits=PanelButtonCommand
frame=false
interior=false
indicator.size=10

[HeaderSection]
inherits=PanelButtonCommand
frame.element=header
interior.element=header
frame.top=3
frame.bottom=3
frame.left=3
frame.right=3
text.focus.color=__TEXT__
text.toggle.color=__PRIMARY__

[SizeGrip]
indicator.element=sizegrip

[Toolbar]
inherits=PanelButtonCommand
indicator.element=toolbar
indicator.size=8
frame=false
interior=false
text.focus.color=__TEXT__

[Slider]
inherits=PanelButtonCommand
frame=true
frame.element=slider
interior.element=slider
frame.top=2
frame.bottom=2
frame.left=2
frame.right=2
focusFrame=false

[SliderCursor]
inherits=PanelButtonCommand
frame=false
interior.element=slidercursor

[Progressbar]
inherits=PanelButtonCommand
frame.element=progress
interior.element=progress
frame.top=2
frame.bottom=2
frame.left=2
frame.right=2
text.normal.color=__TEXT__
text.focus.color=__TEXT__
text.bold=false

[ProgressbarContents]
inherits=PanelButtonCommand
frame=true
frame.element=progress-pattern
interior.element=progress-pattern
frame.top=2
frame.bottom=2
frame.left=2
frame.right=2

[ItemView]
inherits=PanelButtonCommand
text.margin=0
frame.element=itemview
interior.element=itemview
frame.top=3
frame.bottom=3
frame.left=3
frame.right=3
text.margin.top=2
text.margin.bottom=2
text.margin.left=4
text.margin.right=4
text.normal.color=__TEXT__
text.focus.color=__TEXT__
text.press.color=__TEXT__
text.toggle.color=__TEXT__

[Splitter]
inherits=PanelButtonCommand
interior.element=splitter
frame=false
indicator.element=splitter-grip
indicator.size=16

[Scrollbar]
inherits=PanelButtonCommand
indicator.element=arrow
indicator.size=10

[ScrollbarSlider]
inherits=PanelButtonCommand
frame.element=scrollbarslider
interior.element=scrollbarslider
frame.top=2
frame.bottom=2
frame.left=2
frame.right=2
indicator.size=0

[ScrollbarGroove]
inherits=PanelButtonCommand
interior.element=scrollbargroove
frame.element=scrollbargroove
frame.top=2
frame.bottom=2
frame.left=2
frame.right=2

[Menu]
inherits=PanelButtonCommand
frame.top=6
frame.bottom=6
frame.left=6
frame.right=6
frame.element=menu
interior.element=menu
text.normal.color=__TEXT__
text.shadow=false

[MenuItem]
inherits=PanelButtonCommand
frame=true
frame.element=menuitem
interior.element=menuitem
indicator.element=arrow
frame.top=3
frame.bottom=3
frame.left=3
frame.right=3
text.margin.top=3
text.margin.bottom=3
text.margin.left=6
text.margin.right=6
text.normal.color=__TEXT__
text.focus.color=__TEXT__
min_height=+0.4font

[MenuBar]
inherits=PanelButtonCommand
frame=false
interior=false

[MenuBarItem]
inherits=PanelButtonCommand
frame=true
interior.element=menubaritem
frame.element=menubaritem
frame.top=3
frame.bottom=3
frame.left=3
frame.right=3
text.margin.left=6
text.margin.right=6
text.margin.top=2
text.margin.bottom=2
text.normal.color=__TEXT__
text.focus.color=__TEXT__
text.toggle.color=__TEXT__

[TitleBar]
inherits=PanelButtonCommand
frame=false
interior.element=titlebar
indicator.size=16
indicator.element=mdi
text.normal.color=__TEXTDIM__
text.focus.color=__TEXT__
text.bold=true

[ComboBox]
inherits=PanelButtonCommand

[GroupBox]
inherits=GenericFrame
frame=true
frame.element=group
interior=true
interior.element=group
frame.top=4
frame.bottom=4
frame.left=4
frame.right=4
text.normal.color=__PRIMARY__
text.focus.color=__PRIMARY__
text.bold=true

[TabBarFrame]
inherits=GenericFrame
frame=false
interior=false

[ToolTip]
inherits=GenericFrame
frame.top=5
frame.bottom=5
frame.left=5
frame.right=5
interior=true
text.shadow=false
text.margin=2
interior.element=tooltip
frame.element=tooltip
text.normal.color=__TEXT__
text.focus.color=__TEXT__

[StatusBar]
inherits=GenericFrame
frame=false
interior=false

[Window]
interior=true
interior.element=window
frame=false

[WindowTranslucent]
inherits=Window
"""
    rep = {
        "__COMMENT__": "%s - angular neon Kvantum theme (%s)" % (p["name"], p["tagline"].title()),
        "__BG__": p["bg"], "__BASE__": p["base"], "__ALT__": p["alt"], "__SURFACE__": p["surface"],
        "__SURFACE2__": p["surface2"], "__VOID__": p["void"], "__LINE__": p["line"],
        "__SEL__": p["sel_bg"], "__SELDIM__": rgba(p["sel_bg"], 0.55), "__TEXT__": T,
        "__TEXTDIM__": p["text_dim"], "__FAINT__": p["text_faint"], "__SELFG__": p["sel_fg"],
        "__KVOP__": str(p.get("kv_reduce_opacity", 10)), "__LINK__": p["link"], "__VISITED__": p["visited"], "__PRIMARY__": P, "__PRIMARYHI__": p["primary_hi"],
    }
    for k, v in rep.items():
        g = g.replace(k, v)
    return g


def build(p, outdir):
    root = os.path.join(outdir, p["slug"])
    os.makedirs(root, exist_ok=True)
    with open(os.path.join(root, p["slug"] + ".kvconfig"), "w") as fh:
        fh.write(kvconfig(p))
    with open(os.path.join(root, p["slug"] + ".svg"), "w") as fh:
        fh.write(build_svg(p))
    return root
