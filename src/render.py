"""Rasterise SVG -> PNG using the system librsvg + cairo through ctypes.

Used at *build* time only (wallpapers, previews, cursor bitmaps).  No Python
packages are required; librsvg-2 and cairo ship with every KDE desktop.
"""
import ctypes
import ctypes.util
import os
import tempfile


class _RsvgRect(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double),
                ("width", ctypes.c_double), ("height", ctypes.c_double)]


_rsvg = None
_cairo = None


def _load():
    global _rsvg, _cairo
    if _rsvg is not None:
        return
    rsvg_name = ctypes.util.find_library("rsvg-2") or "librsvg-2.so.2"
    cairo_name = ctypes.util.find_library("cairo") or "libcairo.so.2"
    _rsvg = ctypes.CDLL(rsvg_name)
    _cairo = ctypes.CDLL(cairo_name)
    _rsvg.rsvg_handle_new_from_data.restype = ctypes.c_void_p
    _rsvg.rsvg_handle_new_from_data.argtypes = [ctypes.c_char_p, ctypes.c_size_t,
                                                ctypes.POINTER(ctypes.c_void_p)]
    _rsvg.rsvg_handle_render_document.restype = ctypes.c_int
    _rsvg.rsvg_handle_render_document.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                                                  ctypes.POINTER(_RsvgRect),
                                                  ctypes.POINTER(ctypes.c_void_p)]
    _cairo.cairo_image_surface_create.restype = ctypes.c_void_p
    _cairo.cairo_image_surface_create.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
    _cairo.cairo_create.restype = ctypes.c_void_p
    _cairo.cairo_create.argtypes = [ctypes.c_void_p]
    _cairo.cairo_surface_write_to_png.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    _cairo.cairo_destroy.argtypes = [ctypes.c_void_p]
    _cairo.cairo_surface_destroy.argtypes = [ctypes.c_void_p]
    _cairo.cairo_surface_flush.argtypes = [ctypes.c_void_p]
    try:
        gobj = ctypes.CDLL(ctypes.util.find_library("gobject-2.0") or "libgobject-2.0.so.0")
        gobj.g_object_unref.argtypes = [ctypes.c_void_p]
        _rsvg._unref = gobj.g_object_unref
    except OSError:
        _rsvg._unref = None


def available():
    try:
        _load()
        return True
    except OSError:
        return False


def svg_to_png(svg_text, out_path, width, height):
    """Render an SVG string to a PNG file of the given pixel size."""
    _load()
    data = svg_text.encode("utf-8") if isinstance(svg_text, str) else svg_text
    err = ctypes.c_void_p()
    handle = _rsvg.rsvg_handle_new_from_data(data, len(data), ctypes.byref(err))
    if not handle:
        raise RuntimeError("librsvg could not parse SVG for %s" % out_path)
    surface = _cairo.cairo_image_surface_create(0, int(width), int(height))  # ARGB32
    cr = _cairo.cairo_create(surface)
    vp = _RsvgRect(0, 0, float(width), float(height))
    ok = _rsvg.rsvg_handle_render_document(handle, cr, ctypes.byref(vp), ctypes.byref(err))
    _cairo.cairo_surface_flush(surface)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    _cairo.cairo_surface_write_to_png(surface, out_path.encode())
    _cairo.cairo_destroy(cr)
    _cairo.cairo_surface_destroy(surface)
    if _rsvg._unref:
        _rsvg._unref(handle)
    if not ok:
        raise RuntimeError("librsvg failed to render %s" % out_path)
    return out_path


def svg_file_to_png(svg_path, out_path, width, height):
    with open(svg_path, "rb") as f:
        return svg_to_png(f.read(), out_path, width, height)
