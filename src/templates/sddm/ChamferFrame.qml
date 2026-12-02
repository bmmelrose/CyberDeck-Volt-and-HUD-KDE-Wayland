// CyberDeck - chamfered panel drawn with Canvas (no external modules needed)
import QtQuick 2.15

Canvas {
    id: frame
    property color fillColor: "#0a0e14"
    property real fillOpacity: 0.85
    property color borderColor: "#ff4f4a"
    property real borderWidth: 1.5
    property color accentColor: "#3ce8f0"
    property real cut: 14
    // list of cut corners (tl tr br bl) separated by spaces, commas or "+"
    property string cuts: "tl br"
    property string accentCorner: "br"
    property bool showAccent: true
    property bool showTick: true

    onFillColorChanged: requestPaint()
    onFillOpacityChanged: requestPaint()
    onBorderColorChanged: requestPaint()
    onBorderWidthChanged: requestPaint()
    onCutsChanged: requestPaint()
    onCutChanged: requestPaint()
    onAccentColorChanged: requestPaint()
    onAccentCornerChanged: requestPaint()
    onShowAccentChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()

    function has(c) { return String(cuts).split(/[\s,+]+/).indexOf(c) >= 0 }

    function outline(ctx, inset) {
        var w = width, h = height, k = cut, i = inset
        var d = i * (Math.SQRT2 - 1)
        ctx.beginPath()
        if (has("tl")) { ctx.moveTo(i, k + d); ctx.lineTo(k + d, i) } else ctx.moveTo(i, i)
        if (has("tr")) { ctx.lineTo(w - k - d, i); ctx.lineTo(w - i, k + d) } else ctx.lineTo(w - i, i)
        if (has("br")) { ctx.lineTo(w - i, h - k - d); ctx.lineTo(w - k - d, h - i) } else ctx.lineTo(w - i, h - i)
        if (has("bl")) { ctx.lineTo(k + d, h - i); ctx.lineTo(i, h - k - d) } else ctx.lineTo(i, h - i)
        ctx.closePath()
    }

    onPaint: {
        var ctx = getContext("2d")
        ctx.reset()
        ctx.globalAlpha = fillOpacity
        ctx.fillStyle = fillColor
        outline(ctx, 0)
        ctx.fill()
        ctx.globalAlpha = 1.0
        if (borderWidth > 0) {
            ctx.lineWidth = borderWidth
            ctx.strokeStyle = borderColor
            ctx.lineJoin = "miter"
            outline(ctx, borderWidth / 2)
            ctx.stroke()
        }
        var w = width, h = height, k = cut
        if (showAccent && has(accentCorner)) {
            ctx.fillStyle = accentColor
            var t = 4 * Math.SQRT2
            ctx.beginPath()
            if (accentCorner === "br") { ctx.moveTo(w, h - k); ctx.lineTo(w - k, h); ctx.lineTo(w - k - t, h); ctx.lineTo(w, h - k - t) }
            else if (accentCorner === "bl") { ctx.moveTo(k, h); ctx.lineTo(0, h - k); ctx.lineTo(0, h - k - t); ctx.lineTo(k + t, h) }
            else if (accentCorner === "tr") { ctx.moveTo(w - k, 0); ctx.lineTo(w, k); ctx.lineTo(w, k + t); ctx.lineTo(w - k - t, 0) }
            else { ctx.moveTo(0, k); ctx.lineTo(k, 0); ctx.lineTo(k + t, 0); ctx.lineTo(0, k + t) }
            ctx.closePath()
            ctx.fill()
        }
        if (showTick) {
            ctx.fillStyle = borderColor
            var th = borderWidth + 2.5
            var len = Math.min(w * 0.25, 90)
            if (has("tl") && accentCorner !== "tl") ctx.fillRect(k, 0, len, th)
            else if (has("tr") && accentCorner !== "tr") ctx.fillRect(w - k - len, 0, len, th)
        }
    }
}
