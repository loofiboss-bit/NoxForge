// SPDX-License-Identifier: MIT
#include "noxforgestyle.h"

#include "noxforgepalette.h"

#include <algorithm>
#include <cmath>
#include <sys/stat.h>
#include <QtGlobal>
#if QT_VERSION >= QT_VERSION_CHECK(6, 10, 0)
#include <QAccessibilityHints>
#endif
#include <QAbstractItemView>
#include <QApplication>
#include <QComboBox>
#include <QDateTime>
#include <QDir>
#include <QEvent>
#include <QFileInfo>
#include <QFrame>
#include <QGuiApplication>
#include <QIcon>
#include <QList>
#include <QPainter>
#include <QPainterPath>
#include <QPixmap>
#include <QSettings>
#include <QStandardPaths>
#include <QStyleHints>
#include <QStyleOption>
#include <QStyleOptionButton>
#include <QStyleOptionComboBox>
#include <QStyleOptionDockWidget>
#include <QStyleOptionFrame>
#include <QStyleOptionGroupBox>
#include <QStyleOptionHeader>
#include <QStyleOptionMenuItem>
#include <QStyleOptionProgressBar>
#include <QStyleOptionRubberBand>
#include <QStyleOptionSizeGrip>
#include <QStyleOptionSlider>
#include <QStyleOptionSpinBox>
#include <QStyleOptionTab>
#include <QStyleOptionTabBarBase>
#include <QStyleOptionTitleBar>
#include <QStyleOptionToolBox>
#include <QStyleOptionToolButton>
#include <QStyleOptionViewItem>
#include <QTabBar>
#include <QTreeView>
#include <QWidget>

namespace NP = NoxForgePalette;

namespace {

QColor mixedColor(const QColor &from, const QColor &to, qreal progress)
{
    const qreal bounded = qBound(0.0, progress, 1.0);
    return QColor::fromRgbF(
        from.redF() + (to.redF() - from.redF()) * bounded,
        from.greenF() + (to.greenF() - from.greenF()) * bounded,
        from.blueF() + (to.blueF() - from.blueF()) * bounded,
        from.alphaF() + (to.alphaF() - from.alphaF()) * bounded
    );
}

QColor activeAccentPressed(const QColor &accent)
{
    return NP::accentPressedForAccent(accent);
}

QColor activeSurfaceSelected(const QColor &accent, bool obsidian = false)
{
    return NP::surfaceSelectedForAccent(accent, obsidian);
}

QPainterPath surfacePath(const QRectF &rect, bool notched, qreal radius = NP::radius)
{
    const qreal left = rect.left();
    const qreal top = rect.top();
    const qreal right = rect.right();
    const qreal bottom = rect.bottom();
    QPainterPath path;
    path.moveTo(left + (notched ? NP::notch : radius), top);
    path.lineTo(right - radius, top);
    path.quadTo(right, top, right, top + radius);
    path.lineTo(right, bottom - radius);
    path.quadTo(right, bottom, right - radius, bottom);
    path.lineTo(left + radius, bottom);
    path.quadTo(left, bottom, left, bottom - radius);
    path.lineTo(left, top + (notched ? NP::notch : radius));
    if (!notched) {
        path.quadTo(left, top, left + radius, top);
    }
    path.closeSubpath();
    return path;
}

bool enabled(const QStyleOption *option)
{
    return option->state.testFlag(QStyle::State_Enabled);
}

QColor stateSurface(const QStyleOption *option, qreal hover, qreal press, bool obsidian = false)
{
    if (!enabled(option)) {
        return NP::surface(obsidian);
    }
    const QColor hovered = mixedColor(NP::surfaceRaised(obsidian), NP::surfaceHover(obsidian), hover);
    return mixedColor(hovered, NP::surfaceSunken(obsidian), press);
}

void paintSurface(QPainter *painter, const QRect &rect, const QColor &fill,
                  const QColor &stroke, int width = NP::borderWidth, bool notched = false)
{
    painter->save();
    painter->setRenderHint(QPainter::Antialiasing);
    painter->setPen(width > 0 ? QPen(stroke, width) : QPen(Qt::NoPen));
    painter->setBrush(fill);
    const qreal inset = width / 2.0;
    painter->drawPath(surfacePath(QRectF(rect).adjusted(inset, inset, -inset, -inset), notched));
    painter->restore();
}

qreal relativeLuminance(const QColor &color)
{
    auto linearize = [](qreal c) -> qreal {
        return c <= 0.04045 ? c / 12.92 : std::pow((c + 0.055) / 1.055, 2.4);
    };
    return 0.2126 * linearize(color.redF())
         + 0.7152 * linearize(color.greenF())
         + 0.0722 * linearize(color.blueF());
}

qreal contrastRatio(const QColor &first, const QColor &second)
{
    const qreal l1 = relativeLuminance(first);
    const qreal l2 = relativeLuminance(second);
    const qreal lighter = qMax(l1, l2);
    const qreal darker = qMin(l1, l2);
    return (lighter + 0.05) / (darker + 0.05);
}

QPalette::ColorGroup effectiveColorGroup(const QStyleOption *option)
{
    if (!option || !enabled(option)) {
        return QPalette::Disabled;
    }
    return option->state.testFlag(QStyle::State_Active)
        ? QPalette::Active : QPalette::Inactive;
}

struct SelectedSurfaceColors {
    QColor fill;
    QColor stroke;
    QColor rail;
    bool lightSelectionFill = false;
};

SelectedSurfaceColors resolveSelectedSurfaceColors(
    bool focused, bool obsidian, const QColor &accent,
    const QPalette *palette, QPalette::ColorGroup cg)
{
    // Respect external text painters (Kirigami ItemDelegate / QCommonStyle CE_ItemViewItem):
    // when QPalette::HighlightedText is dark ink (e.g. #0D1419 / #000000 from NoxForgeDark.colors
    // or KDE's dynamic AccentColor), painting a dark #223429 fill makes selected text invisible.
    if (palette) {
        const QColor textColor = palette->color(cg, QPalette::HighlightedText);
        if (textColor.isValid() && relativeLuminance(textColor) < 0.35) {
            QColor fill = palette->color(cg, QPalette::Highlight);
            if (!fill.isValid() || contrastRatio(fill, textColor) < 4.5) {
                fill = activeAccentPressed(accent);
            }
            if (contrastRatio(fill, textColor) < 4.5) {
                fill = accent;
            }
            if (contrastRatio(fill, textColor) < 4.5) {
                fill = NP::textPrimary(obsidian);
            }
            if (cg == QPalette::Disabled) {
                const QColor muted = mixedColor(fill, NP::surfaceRaised(obsidian), 0.35);
                if (contrastRatio(muted, textColor) >= 3.5) {
                    fill = muted;
                }
            }
            const QColor stroke = focused ? NP::textPrimary(obsidian) : accent;
            return {fill, stroke, stroke, true};
        }
    }

    const QColor fill = cg == QPalette::Disabled
        ? NP::surface(obsidian) : activeSurfaceSelected(accent, obsidian);
    const QColor rail = cg == QPalette::Disabled
        ? NP::textDisabled(obsidian) : accent;
    const QColor stroke = focused ? rail : NP::borderStrong(obsidian);
    return {fill, stroke, rail, false};
}

void paintSelectedSurface(QPainter *painter, const QRect &rect, Qt::LayoutDirection direction,
                          bool focused = false, bool obsidian = false, const QColor &accent = NP::accent(),
                          const QPalette *palette = nullptr, QPalette::ColorGroup cg = QPalette::Active)
{
    const auto colors = resolveSelectedSurfaceColors(focused, obsidian, accent, palette, cg);
    paintSurface(painter, rect, colors.fill, colors.stroke,
                 focused ? NP::focusWidth : NP::borderWidth, true);
    if (colors.lightSelectionFill) {
        return;
    }
    painter->save();
    painter->setPen(Qt::NoPen);
    painter->setBrush(colors.rail);
    const int markerX = direction == Qt::RightToLeft
        ? rect.right() - NP::activeMarkerWidth + 1 : rect.left();
    painter->drawRect(markerX, rect.top() + NP::compactRadius,
                      NP::activeMarkerWidth, qMax(1, rect.height() - 2 * NP::compactRadius));
    painter->restore();
}

void paintSelectedRowBand(QPainter *painter, const QRect &rect, Qt::LayoutDirection direction,
                          bool drawLeadingRail, bool focused, bool obsidian, const QColor &accent,
                          const QPalette *palette, QPalette::ColorGroup cg)
{
    const auto colors = resolveSelectedSurfaceColors(focused, obsidian, accent, palette, cg);
    painter->save();
    painter->fillRect(rect, colors.fill);
    if (focused) {
        painter->fillRect(QRect(rect.left(), rect.top(), rect.width(), 1), colors.stroke);
        painter->fillRect(QRect(rect.left(), rect.bottom(), rect.width(), 1), colors.stroke);
    }
    if (drawLeadingRail && !colors.lightSelectionFill && rect.height() >= 6) {
        painter->setPen(Qt::NoPen);
        painter->setBrush(colors.rail);
        const int markerX = direction == Qt::RightToLeft
            ? rect.right() - NP::activeMarkerWidth + 1 : rect.left();
        painter->drawRect(markerX, rect.top() + 2,
                          NP::activeMarkerWidth, qMax(1, rect.height() - 4));
    }
    painter->restore();
}

void paintMenuBarSurface(QPainter *painter, const QRect &rect, bool obsidian, bool active,
                         const QColor &borderColor, bool drawBottomBorder)
{
    const QColor fill = active ? NP::surfaceRaised(obsidian) : NP::surface(obsidian);
    painter->fillRect(rect, fill);
    if (drawBottomBorder && rect.height() >= 2) {
        painter->fillRect(QRect(rect.left(), rect.bottom(), rect.width(), 1), borderColor);
    }
}

void paintArrow(QPainter *painter, const QRect &rect, Qt::ArrowType arrow, const QColor &color)
{
    const QPoint center = rect.center();
    QPolygon points;
    if (arrow == Qt::DownArrow) points << QPoint(center.x() - 4, center.y() - 2) << QPoint(center.x(), center.y() + 2) << QPoint(center.x() + 4, center.y() - 2);
    if (arrow == Qt::UpArrow) points << QPoint(center.x() - 4, center.y() + 2) << QPoint(center.x(), center.y() - 2) << QPoint(center.x() + 4, center.y() + 2);
    if (arrow == Qt::LeftArrow) points << QPoint(center.x() + 2, center.y() - 4) << QPoint(center.x() - 2, center.y()) << QPoint(center.x() + 2, center.y() + 4);
    if (arrow == Qt::RightArrow) points << QPoint(center.x() - 2, center.y() - 4) << QPoint(center.x() + 2, center.y()) << QPoint(center.x() - 2, center.y() + 4);
    painter->save();
    painter->setRenderHint(QPainter::Antialiasing);
    painter->setPen(QPen(color, 2, Qt::SolidLine, Qt::SquareCap, Qt::MiterJoin));
    painter->setBrush(Qt::NoBrush);
    painter->drawPolyline(points);
    painter->restore();
}

void paintCloseIndicator(QPainter *painter, const QRect &rect, const QColor &color)
{
    const int extent = qMax(6, qMin(rect.width(), rect.height()) / 3);
    const QPoint center = rect.center();
    painter->save();
    painter->setRenderHint(QPainter::Antialiasing);
    painter->setPen(QPen(color, 2, Qt::SolidLine, Qt::SquareCap, Qt::MiterJoin));
    painter->drawLine(center + QPoint(-extent, -extent), center + QPoint(extent, extent));
    painter->drawLine(center + QPoint(extent, -extent), center + QPoint(-extent, extent));
    painter->restore();
}

template<typename Option>
void drawLabelWithPalette(const QCommonStyle *style, QStyle::ControlElement element,
                          const Option &option, QPainter *painter,
                          const QWidget *widget, QPalette::ColorRole role,
                          bool obsidian)
{
    Option copy = option;
    const QColor text = enabled(&option) ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian);
    copy.palette.setColor(QPalette::Active, role, text);
    copy.palette.setColor(QPalette::Inactive, role, text);
    copy.palette.setColor(QPalette::Disabled, role, NP::textDisabled(obsidian));
    style->QCommonStyle::drawControl(element, &copy, painter, widget);
}

void paintTitleButtonGlyph(QPainter *painter, const QRect &rect,
                           QStyle::SubControl sub, const QColor &color)
{
    const QPoint c = rect.center();
    const int r = qMax(3, qMin(rect.width(), rect.height()) / 4);
    painter->save();
    painter->setRenderHint(QPainter::Antialiasing);
    painter->setPen(QPen(color, 1.5, Qt::SolidLine, Qt::SquareCap, Qt::MiterJoin));
    painter->setBrush(Qt::NoBrush);
    if (sub == QStyle::SC_TitleBarCloseButton || sub == QStyle::SC_MdiCloseButton) {
        painter->drawLine(c + QPoint(-r, -r), c + QPoint(r, r));
        painter->drawLine(c + QPoint(r, -r), c + QPoint(-r, r));
    } else if (sub == QStyle::SC_TitleBarMinButton || sub == QStyle::SC_MdiMinButton) {
        painter->drawLine(c + QPoint(-r, r / 2), c + QPoint(r, r / 2));
    } else if (sub == QStyle::SC_TitleBarMaxButton) {
        painter->drawRect(QRect(c.x() - r, c.y() - r, r * 2, r * 2));
    } else if (sub == QStyle::SC_TitleBarNormalButton || sub == QStyle::SC_MdiNormalButton) {
        painter->drawRect(QRect(c.x() - r, c.y() - r + 2, r * 2 - 2, r * 2 - 2));
        painter->drawLine(c.x() - r + 2, c.y() - r, c.x() + r, c.y() - r);
        painter->drawLine(c.x() + r, c.y() - r, c.x() + r, c.y() + r - 2);
    } else if (sub == QStyle::SC_TitleBarShadeButton) {
        paintArrow(painter, rect, Qt::UpArrow, color);
    } else if (sub == QStyle::SC_TitleBarUnshadeButton) {
        paintArrow(painter, rect, Qt::DownArrow, color);
    }
    painter->restore();
}

} // namespace

NoxForgeStyle::NoxForgeStyle()
    : m_motion(this)
    , m_configWatcher(this)
{
    setObjectName(QStringLiteral("NoxForge"));
    connect(&m_configWatcher, &QFileSystemWatcher::fileChanged, this, [this]() {
        m_configDirty = true;
    });
    connect(&m_configWatcher, &QFileSystemWatcher::directoryChanged, this, [this]() {
        m_configDirty = true;
    });
    if (qApp) {
        qApp->installEventFilter(this);
    }
}

NoxForgeStyle::~NoxForgeStyle()
{
    if (qApp) {
        qApp->removeEventFilter(this);
    }
}

bool NoxForgeStyle::eventFilter(QObject *watched, QEvent *event)
{
    if (watched == qApp && event && event->type() == QEvent::ApplicationPaletteChange) {
        m_configDirty = true;
    }
    return QCommonStyle::eventFilter(watched, event);
}

bool NoxForgeStyle::isHighContrastMode() const
{
    const QString env = qEnvironmentVariable("NOXFORGE_HIGH_CONTRAST").trimmed().toLower();
    if (env == QLatin1String("1") || env == QLatin1String("true")
        || env == QLatin1String("yes") || env == QLatin1String("on")) {
        return true;
    }
    if (env == QLatin1String("0") || env == QLatin1String("false")
        || env == QLatin1String("no") || env == QLatin1String("off")) {
        return false;
    }
#if QT_VERSION >= QT_VERSION_CHECK(6, 10, 0)
    if (const auto *hints = QGuiApplication::styleHints()) {
        if (const auto *a11y = hints->accessibility()) {
            return a11y->contrastPreference() == Qt::ContrastPreference::HighContrast;
        }
    }
#endif
    return false;
}

QColor NoxForgeStyle::resolvedBorder(bool obsidian, bool strong) const
{
    if (isHighContrastMode()) {
        return strong ? NP::textSecondary(obsidian) : NP::edgeHighlight(obsidian);
    }
    return strong ? NP::borderStrong(obsidian) : NP::border(obsidian);
}

void NoxForgeStyle::refreshConfigCache() const
{
    const QString currentXdg = qEnvironmentVariable("XDG_CONFIG_HOME");
    QString path = m_cachedConfigPath;
    if (m_configDirty || path.isEmpty() || currentXdg != m_cachedXdgConfigHome) {
        path = QStandardPaths::locate(
            QStandardPaths::GenericConfigLocation, QStringLiteral("kdeglobals"));
        m_cachedXdgConfigHome = currentXdg;
    }
    const QFileInfo info(path);
    const bool exists = !path.isEmpty() && info.exists();
    qint64 inode = 0;
    qint64 mtimeSec = 0;
    qint64 mtimeNsec = 0;
    qint64 ctimeSec = 0;
    qint64 ctimeNsec = 0;
    qint64 sz = -1;
    if (exists) {
        struct stat st {};
        if (::stat(QFile::encodeName(path).constData(), &st) == 0) {
            inode = static_cast<qint64>(st.st_ino);
            mtimeSec = static_cast<qint64>(st.st_mtim.tv_sec);
            mtimeNsec = static_cast<qint64>(st.st_mtim.tv_nsec);
            ctimeSec = static_cast<qint64>(st.st_ctim.tv_sec);
            ctimeNsec = static_cast<qint64>(st.st_ctim.tv_nsec);
            sz = static_cast<qint64>(st.st_size);
        } else {
            mtimeSec = info.lastModified().toMSecsSinceEpoch();
            ctimeSec = info.metadataChangeTime().toMSecsSinceEpoch();
            sz = info.size();
        }
    }

    if (!m_configDirty
        && path == m_cachedConfigPath
        && inode == m_cachedConfigInode
        && mtimeSec == m_cachedConfigMtimeSec
        && mtimeNsec == m_cachedConfigMtimeNsec
        && ctimeSec == m_cachedConfigCtimeSec
        && ctimeNsec == m_cachedConfigCtimeNsec
        && sz == m_cachedConfigSize) {
        return;
    }

    if (path != m_cachedConfigPath) {
        if (!m_configWatcher.files().isEmpty()) {
            m_configWatcher.removePaths(m_configWatcher.files());
        }
        if (!m_configWatcher.directories().isEmpty()) {
            m_configWatcher.removePaths(m_configWatcher.directories());
        }
        if (exists) {
            m_configWatcher.addPath(path);
            const QString parentDir = info.absolutePath();
            if (!parentDir.isEmpty() && QDir(parentDir).exists()) {
                m_configWatcher.addPath(parentDir);
            }
        }
    } else if (exists && !m_configWatcher.files().contains(path)) {
        m_configWatcher.addPath(path);
    }

    m_cachedConfigPath = path;
    m_cachedConfigInode = inode;
    m_cachedConfigMtimeSec = mtimeSec;
    m_cachedConfigMtimeNsec = mtimeNsec;
    m_cachedConfigCtimeSec = ctimeSec;
    m_cachedConfigCtimeNsec = ctimeNsec;
    m_cachedConfigSize = sz;
    m_configDirty = false;
    m_cachedScheme.clear();
    m_cachedAccent = QColor();
    m_cachedMotionScale = 1.0;
    m_cachedHasSingleClick = false;
    m_cachedSingleClick = false;

    if (!exists) {
        m_motion.setDurationScale(m_cachedMotionScale);
        return;
    }

    auto parseColorVariant = [](const QVariant &val) -> QColor {
        if (!val.isValid()) {
            return {};
        }
        if (val.metaType().id() != QMetaType::QStringList) {
            const QString s = val.toString().trimmed();
            if (s.startsWith(QLatin1Char('#'))) {
                const QColor c(s);
                return c.isValid() ? c : QColor();
            }
        }
        QStringList parts;
        if (val.metaType().id() == QMetaType::QStringList) {
            parts = val.toStringList();
        } else {
            const QString accentStr = val.toString().trimmed();
            if (!accentStr.isEmpty()) {
                parts = accentStr.split(QLatin1Char(','));
            }
        }
        if (parts.size() >= 3) {
            bool okR = false, okG = false, okB = false;
            const int r = parts[0].trimmed().toInt(&okR);
            const int g = parts[1].trimmed().toInt(&okG);
            const int b = parts[2].trimmed().toInt(&okB);
            if (okR && okG && okB
                && r >= 0 && r <= 255
                && g >= 0 && g <= 255
                && b >= 0 && b <= 255) {
                return QColor(r, g, b);
            }
        }
        return {};
    };

    QSettings settings(path, QSettings::IniFormat);
    settings.beginGroup(QStringLiteral("General"));
    m_cachedScheme = settings.value(QStringLiteral("ColorScheme")).toString();
    m_cachedAccent = parseColorVariant(settings.value(QStringLiteral("AccentColor")));
    settings.endGroup();

    if (!m_cachedAccent.isValid()) {
        settings.beginGroup(QStringLiteral("Colors:Selection"));
        m_cachedAccent = parseColorVariant(settings.value(QStringLiteral("DecorationFocus")));
        settings.endGroup();
    }

    settings.beginGroup(QStringLiteral("KDE"));
    bool validAnim = false;
    const qreal factor = settings.value(QStringLiteral("AnimationDurationFactor"), 1.0).toDouble(&validAnim);
    m_cachedMotionScale = validAnim ? qBound(0.0, factor, 4.0) : 1.0;
    if (settings.contains(QStringLiteral("SingleClick"))) {
        m_cachedHasSingleClick = true;
        m_cachedSingleClick = settings.value(QStringLiteral("SingleClick")).toBool();
    }
    settings.endGroup();

    m_motion.setDurationScale(m_cachedMotionScale);
}

bool NoxForgeStyle::isObsidianConfig() const
{
    const QString env = qEnvironmentVariable("NOXFORGE_VARIANT");
    if (env.compare(QLatin1String("obsidian"), Qt::CaseInsensitive) == 0) {
        return true;
    }
    if (env.compare(QLatin1String("standard"), Qt::CaseInsensitive) == 0
        || env.compare(QLatin1String("graphite"), Qt::CaseInsensitive) == 0) {
        return false;
    }
    refreshConfigCache();
    return m_cachedScheme.contains(QStringLiteral("Obsidian"), Qt::CaseInsensitive);
}

bool NoxForgeStyle::isObsidianMode(const QStyleOption *option, const QWidget *widget) const
{
    if (option) {
        const QColor base = option->palette.color(QPalette::Base);
        if (base.isValid() && base.red() == 0 && base.green() == 0 && base.blue() == 0 && base.alpha() > 0) {
            return true;
        }
    }
    if (widget) {
        const QColor base = widget->palette().color(QPalette::Base);
        if (base.isValid() && base.red() == 0 && base.green() == 0 && base.blue() == 0 && base.alpha() > 0) {
            return true;
        }
    }
    return isObsidianConfig();
}

QColor NoxForgeStyle::activeAccent(const QStyleOption *option) const
{
    const QString env = qEnvironmentVariable("NOXFORGE_ACCENT").trimmed();
    if (!env.isEmpty()) {
        const QColor named = NP::accentByName(env);
        if (named.isValid()) {
            return named;
        }
    }

    refreshConfigCache();
    if (m_cachedAccent.isValid()) {
        return m_cachedAccent;
    }

    if (option && (option->palette.resolveMask() & (QPalette::ResolveMask(1) << QPalette::Accent))) {
        const QColor palAccent = option->palette.color(QPalette::Accent);
        if (palAccent.isValid()) {
            return palAccent;
        }
    }

    return NP::accent();
}

QPalette NoxForgeStyle::standardPalette() const
{
    QPalette palette;
    const_cast<NoxForgeStyle *>(this)->polish(palette);
    return palette;
}

void NoxForgeStyle::polish(QPalette &palette)
{
    const bool obsidian = isObsidianConfig();
    const auto pal = NP::palette(obsidian);
    const QColor accent = activeAccent();
    const QColor surfSel = activeSurfaceSelected(accent, obsidian);
    palette.setColor(QPalette::Window, pal.surface);
    palette.setColor(QPalette::WindowText, pal.textPrimary);
    palette.setColor(QPalette::Base, pal.background);
    palette.setColor(QPalette::AlternateBase, pal.surface);
    palette.setColor(QPalette::Text, pal.textPrimary);
    palette.setColor(QPalette::Button, pal.surfaceRaised);
    palette.setColor(QPalette::ButtonText, pal.textPrimary);
    palette.setColor(QPalette::Light, pal.borderStrong);
    palette.setColor(QPalette::Midlight, pal.border);
    palette.setColor(QPalette::Mid, pal.border);
    palette.setColor(QPalette::Dark, pal.background);
    palette.setColor(QPalette::Shadow, obsidian ? QColor(QStringLiteral("#000000")) : QColor(QStringLiteral("#080B0E")));
    palette.setColor(QPalette::Highlight, surfSel);
    palette.setColor(QPalette::HighlightedText, pal.textPrimary);
    palette.setColor(QPalette::PlaceholderText, pal.textDisabled);
    palette.setColor(QPalette::Link, pal.cyan);
    palette.setColor(QPalette::LinkVisited, pal.violet);
    palette.setColor(QPalette::ToolTipBase, pal.surfaceRaised);
    palette.setColor(QPalette::ToolTipText, pal.textPrimary);
    palette.setColor(QPalette::Accent, accent);
    for (QPalette::ColorRole role : {QPalette::WindowText, QPalette::Text, QPalette::ButtonText}) {
        palette.setColor(QPalette::Disabled, role, pal.textDisabled);
    }
}

void NoxForgeStyle::polish(QWidget *widget)
{
    QCommonStyle::polish(widget);
    m_motion.setDurationScale(motionScale(widget));
    const bool hoverEffects = QApplication::styleHints()
        ? QApplication::styleHints()->useHoverEffects() : true;
    m_motion.polish(widget, hoverEffects);
}

void NoxForgeStyle::unpolish(QWidget *widget)
{
    m_motion.unpolish(widget);
    QCommonStyle::unpolish(widget);
}

qreal NoxForgeStyle::motionScale(const QWidget *widget) const
{
    Q_UNUSED(widget)
    refreshConfigCache();
    return m_cachedMotionScale;
}

qreal NoxForgeStyle::motionValue(
    const QWidget *widget, NoxForgeMotion::Channel channel, bool target) const
{
    return m_motion.value(widget, channel, target);
}

int NoxForgeStyle::pixelMetric(PixelMetric metric, const QStyleOption *option, const QWidget *widget) const
{
    switch (metric) {
    case PM_DefaultFrameWidth: return 1;
    case PM_ButtonMargin: return 8;
    case PM_ButtonDefaultIndicator: return 0;
    case PM_ButtonShiftHorizontal:
    case PM_ButtonShiftVertical: return 0;
    case PM_HeaderMargin: return 6;
    case PM_HeaderMarkSize: return 10;
    case PM_LayoutHorizontalSpacing:
    case PM_LayoutVerticalSpacing: return 8;
    case PM_ScrollBarExtent: return 16;
    case PM_SliderThickness: return 18;
    case PM_SliderLength: return 18;
    case PM_IndicatorWidth:
    case PM_IndicatorHeight:
    case PM_ExclusiveIndicatorWidth:
    case PM_ExclusiveIndicatorHeight: return 16;
    case PM_TabBarTabHSpace: return 20;
    case PM_TabBarTabVSpace: return 10;
    case PM_ToolBarIconSize: return 22;
    case PM_ToolBarFrameWidth: return 0;
    case PM_ToolBarItemMargin: return 2;
    case PM_ToolBarItemSpacing: return 4;
    case PM_ToolBarHandleExtent: return 10;
    case PM_ToolBarSeparatorExtent: return 8;
    case PM_SmallIconSize: return 16;
    case PM_MenuBarPanelWidth: return 0;
    case PM_MenuBarVMargin: return 0;
    case PM_MenuBarHMargin: return 4;
    case PM_MenuBarItemSpacing: return 2;
    case PM_MenuPanelWidth: return 1;
    case PM_MenuHMargin: return 2;
    case PM_MenuVMargin: return 4;
    case PM_MenuButtonIndicator: return 20;
    case PM_SubMenuOverlap: return 0;
    case PM_DockWidgetSeparatorExtent: return 1;
    // QSplitter expands a one-pixel handle's grab area into adjacent panes.
    // Keep the visual metric narrow for other consumers, such as Dolphin's
    // compact status bar, which uses it to size the clipped border.
    case PM_SplitterWidth: return 1;
    default: return QCommonStyle::pixelMetric(metric, option, widget);
    }
}

int NoxForgeStyle::styleHint(StyleHint hint, const QStyleOption *option,
                             const QWidget *widget, QStyleHintReturn *returnData) const
{
    switch (hint) {
    case SH_UnderlineShortcut:
    case SH_MenuBar_AltKeyNavigation:
        return QCommonStyle::styleHint(hint, option, widget, returnData);
    case SH_Menu_MouseTracking:
        return 1;
    case SH_ItemView_ActivateItemOnSingleClick: {
        refreshConfigCache();
        if (m_cachedHasSingleClick) {
            return m_cachedSingleClick ? 1 : 0;
        }
        return QCommonStyle::styleHint(hint, option, widget, returnData);
    }
    case SH_FocusFrame_AboveWidget: return 1;
    case SH_Widget_Animation_Duration:
        return qRound(NP::productiveDuration * motionScale(widget));
    default: return QCommonStyle::styleHint(hint, option, widget, returnData);
    }
}

QSize NoxForgeStyle::sizeFromContents(ContentsType type, const QStyleOption *option,
                                      const QSize &contentsSize, const QWidget *widget) const
{
    QSize size = QCommonStyle::sizeFromContents(type, option, contentsSize, widget);
    switch (type) {
    case CT_PushButton:
        size.setHeight(qMax(size.height(), NP::controlHeight));
        size.setWidth(std::max({size.width(), contentsSize.width() + 20, 48}));
        break;
    case CT_ComboBox:
        // SC_ComboBoxEditField reserves 2..8px leading inset + 22..30px arrow button (+ embedded edit contents).
        size.setHeight(qMax(size.height(), NP::controlHeight));
        size.setWidth(std::max({size.width(), contentsSize.width() + 50, 68}));
        break;
    case CT_LineEdit:
        // SE_LineEditContents reserves 8px horizontal and 4px vertical insets on each side.
        size.setHeight(std::max({size.height(), contentsSize.height() + 8, NP::controlHeight}));
        size.setWidth(std::max({size.width(), contentsSize.width() + 18, 48}));
        break;
    case CT_SpinBox:
        // SC_SpinBoxEditField reserves 4px leading inset + 26px buttons (+ 16px inner QLineEdit padding).
        size.setHeight(qMax(size.height(), NP::controlHeight));
        size.setWidth(std::max({size.width(), contentsSize.width() + 52, 72}));
        break;
    case CT_MenuItem: {
        const auto *item = qstyleoption_cast<const QStyleOptionMenuItem *>(option);
        if (!item) {
            size.setHeight(qMax(size.height(), 30));
            break;
        }
        if (item->menuItemType == QStyleOptionMenuItem::Separator) {
            size.setHeight(qMax(size.height(), 8));
            size.setWidth(qMax(size.width(), 10));
            break;
        }

        const bool hasLeading = (item->maxIconWidth > 0)
            || item->menuHasCheckableItems
            || !item->icon.isNull()
            || item->checked
            || item->checkType != QStyleOptionMenuItem::NotCheckable;

        const int iconWidth = std::max({item->maxIconWidth, pixelMetric(PM_SmallIconSize, option, widget), 16});
        const int leadingWidth = hasLeading ? (iconWidth + 8) : 0;
        const int leftOffset = hasLeading ? (6 + leadingWidth + 8) : 14;
        const int rightMargin = (item->menuItemType == QStyleOptionMenuItem::SubMenu) ? 28 : 16;

        const QStringList parts = item->text.split(QLatin1Char('\t'));
        const QString mainText = parts.value(0);
        const QString shortcutText = parts.value(1);

        const int textWidth = qMax(
            item->fontMetrics.horizontalAdvance(mainText),
            item->fontMetrics.boundingRect(QRect(0, 0, 10000, 1000), Qt::TextShowMnemonic, mainText).width()
        );
        const int fontHeight = item->fontMetrics.height();
        const int textHeight = qMax(contentsSize.height(), fontHeight);
        const int itemHeight = std::max({textHeight + 10, item->maxIconWidth + 10, 30});

        int itemWidth = leftOffset + textWidth + rightMargin;
        if (!shortcutText.isEmpty()) {
            const int shortcutWidth = item->fontMetrics.horizontalAdvance(shortcutText);
            itemWidth += 20 + shortcutWidth;
        }
        itemWidth += 8;

        size.setWidth(qMax(size.width(), itemWidth));
        size.setHeight(qMax(size.height(), itemHeight));
        break;
    }
    case CT_MenuBarItem: {
        const auto *item = qstyleoption_cast<const QStyleOptionMenuItem *>(option);
        int textWidth = contentsSize.width();
        int fontHeight = contentsSize.height();
        if (item) {
            textWidth = qMax(
                item->fontMetrics.horizontalAdvance(item->text),
                item->fontMetrics.boundingRect(QRect(0, 0, 10000, 1000), Qt::TextShowMnemonic, item->text).width()
            );
            fontHeight = item->fontMetrics.height();
        }
        size.setHeight(std::max({size.height(), fontHeight + 10, 30}));
        size.setWidth(std::max({size.width(), textWidth + 24, 44}));
        break;
    }
    case CT_ToolButton: {
        const auto *tool = qstyleoption_cast<const QStyleOptionToolButton *>(option);
        const bool hasMenu = tool && (tool->features.testFlag(QStyleOptionToolButton::Menu)
            || tool->features.testFlag(QStyleOptionToolButton::MenuButtonPopup)
            || tool->features.testFlag(QStyleOptionToolButton::HasMenu));
        const int extraW = hasMenu ? 28 : 12;
        size.setWidth(qMax(size.width(), contentsSize.width() + extraW));
        size.setHeight(qMax(size.height(), NP::controlHeight));
        break;
    }
    case CT_TabBarTab:
        size.setWidth(size.width() + 10);
        size.setHeight(qMax(size.height(), 32));
        break;
    case CT_HeaderSection: {
        const auto *header = qstyleoption_cast<const QStyleOptionHeader *>(option);
        const bool hasSort = header && header->sortIndicator != QStyleOptionHeader::None;
        const int extraW = 12 + (hasSort ? 16 : 0);
        size.setWidth(qMax(size.width(), contentsSize.width() + extraW));
        size.setHeight(std::max({size.height(), contentsSize.height() + 10, 28}));
        break;
    }
    case CT_ItemViewItem:
        // Compensate for SE_ItemViewItemText leading/trailing clearance so auto-sized
        // columns (e.g. KFileWidget / QTreeView Date & Size) never elide their values.
        size.setWidth(size.width() + 14);
        break;
    default: break;
    }
    return size;
}

QRect NoxForgeStyle::subControlRect(ComplexControl control, const QStyleOptionComplex *option,
                                    SubControl subControl, const QWidget *widget) const
{
    if (control == CC_ScrollBar) {
        const auto *scroll = qstyleoption_cast<const QStyleOptionSlider *>(option);
        if (!scroll)
            return QCommonStyle::subControlRect(control, option, subControl, widget);
        if (subControl == SC_ScrollBarAddLine || subControl == SC_ScrollBarSubLine) return QRect();
        const QRect groove = option->rect.adjusted(2, 2, -2, -2);
        if (subControl == SC_ScrollBarGroove) return groove;
        if (subControl == SC_ScrollBarSlider) {
            const bool horizontal = scroll->orientation == Qt::Horizontal;
            const int length = horizontal ? groove.width() : groove.height();
            const qint64 range = static_cast<qint64>(scroll->maximum) - static_cast<qint64>(scroll->minimum);
            const qint64 page = qMax<qint64>(1, scroll->pageStep);
            const qint64 span = range + page;
            const int thumb = qBound(
                18,
                (range > 0 && span > 0)
                    ? static_cast<int>((static_cast<qint64>(length) * page) / span)
                    : length,
                length);
            const int available = qMax(0, length - thumb);
            const int position = sliderPositionFromValue(scroll->minimum, scroll->maximum,
                                                         scroll->sliderPosition, available,
                                                         scroll->upsideDown);
            return horizontal
                ? QRect(groove.left() + position, groove.top(), thumb, groove.height())
                : QRect(groove.left(), groove.top() + position, groove.width(), thumb);
        }
        if (subControl == SC_ScrollBarSubPage || subControl == SC_ScrollBarAddPage) {
            const bool horizontal = scroll->orientation == Qt::Horizontal;
            const QRect slider = subControlRect(control, option, SC_ScrollBarSlider, widget);
            const QRect before = horizontal
                ? QRect(groove.left(), groove.top(),
                        qMax(0, slider.left() - groove.left()), groove.height())
                : QRect(groove.left(), groove.top(), groove.width(),
                        qMax(0, slider.top() - groove.top()));
            const QRect after = horizontal
                ? QRect(slider.right() + 1, groove.top(),
                        qMax(0, groove.right() - slider.right()), groove.height())
                : QRect(groove.left(), slider.bottom() + 1, groove.width(),
                        qMax(0, groove.bottom() - slider.bottom()));
            const bool subPageIsBefore = !scroll->upsideDown;
            return (subControl == SC_ScrollBarSubPage) == subPageIsBefore ? before : after;
        }
    }
    if (control == CC_ComboBox) {
        const auto *combo = qstyleoption_cast<const QStyleOptionComboBox *>(option);
        const int arrowWidth = (option->rect.width() <= 140) ? 22 : 30;
        const int leadInset = (combo && combo->editable) ? 2 : 8;
        const QRect logicalArrow(option->rect.right() - arrowWidth + 1, option->rect.top(),
                                 arrowWidth, option->rect.height());
        if (subControl == SC_ComboBoxArrow)
            return visualRect(option->direction, option->rect, logicalArrow);
        if (subControl == SC_ComboBoxEditField)
            return visualRect(option->direction, option->rect,
                              option->rect.adjusted(leadInset, 1, -arrowWidth, -1));
    }
    if (control == CC_SpinBox) {
        const int buttonWidth = 26;
        const int half = option->rect.height() / 2;
        const QRect logicalButtons(option->rect.right() - buttonWidth + 1, option->rect.top(),
                                   buttonWidth, option->rect.height());
        if (subControl == SC_SpinBoxUp)
            return visualRect(option->direction, option->rect,
                              QRect(logicalButtons.left(), logicalButtons.top(), buttonWidth, half));
        if (subControl == SC_SpinBoxDown)
            return visualRect(option->direction, option->rect,
                              QRect(logicalButtons.left(), logicalButtons.top() + half,
                                    buttonWidth, option->rect.height() - half));
        if (subControl == SC_SpinBoxEditField)
            return visualRect(option->direction, option->rect,
                              option->rect.adjusted(4, 1, -buttonWidth - 1, -1));
    }
    if (control == CC_Slider) {
        const auto *slider = qstyleoption_cast<const QStyleOptionSlider *>(option);
        if (!slider)
            return QCommonStyle::subControlRect(control, option, subControl, widget);
        constexpr int handleLength = 18;
        if (subControl == SC_SliderGroove) {
            return slider->orientation == Qt::Horizontal
                ? QRect(option->rect.left() + handleLength / 2, option->rect.center().y() - 2,
                        qMax(1, option->rect.width() - handleLength), 4)
                : QRect(option->rect.center().x() - 2, option->rect.top() + handleLength / 2,
                        4, qMax(1, option->rect.height() - handleLength));
        }
        if (subControl == SC_SliderHandle) {
            const bool horizontal = slider->orientation == Qt::Horizontal;
            const int available = qMax(0, (horizontal ? option->rect.width() : option->rect.height()) - handleLength);
            const int position = sliderPositionFromValue(slider->minimum, slider->maximum,
                                                         slider->sliderPosition, available,
                                                         slider->upsideDown);
            return horizontal
                ? QRect(option->rect.left() + position, option->rect.center().y() - handleLength / 2,
                        handleLength, handleLength)
                : QRect(option->rect.center().x() - handleLength / 2, option->rect.top() + position,
                        handleLength, handleLength);
        }
    }
    if (control == CC_ToolButton) {
        const auto *tool = qstyleoption_cast<const QStyleOptionToolButton *>(option);
        if (!tool)
            return QCommonStyle::subControlRect(control, option, subControl, widget);
        const bool hasMenu = tool->features.testFlag(QStyleOptionToolButton::Menu)
            || tool->features.testFlag(QStyleOptionToolButton::MenuButtonPopup)
            || tool->features.testFlag(QStyleOptionToolButton::HasMenu);
        const int menuWidth = hasMenu ? 24 : 0;
        const QRect logicalMenu(option->rect.right() - menuWidth + 1, option->rect.top(),
                                menuWidth, option->rect.height());
        if (subControl == SC_ToolButtonMenu)
            return hasMenu ? visualRect(option->direction, option->rect, logicalMenu) : QRect();
        if (subControl == SC_ToolButton)
            return visualRect(option->direction, option->rect,
                              option->rect.adjusted(0, 0, -menuWidth, 0));
    }
    if (control == CC_MdiControls) {
        const int btnExtent = qMin(22, option->rect.height());
        const int gap = 2;
        const int y = option->rect.top() + (option->rect.height() - btnExtent) / 2;
        int right = option->rect.right();
        QRect closeRect, normalRect, minRect;
        if (option->subControls.testFlag(SC_MdiCloseButton)) {
            closeRect = QRect(right - btnExtent + 1, y, btnExtent, btnExtent);
            right = closeRect.left() - gap - 1;
        }
        if (option->subControls.testFlag(SC_MdiNormalButton)) {
            normalRect = QRect(right - btnExtent + 1, y, btnExtent, btnExtent);
            right = normalRect.left() - gap - 1;
        }
        if (option->subControls.testFlag(SC_MdiMinButton)) {
            minRect = QRect(right - btnExtent + 1, y, btnExtent, btnExtent);
        }
        if (subControl == SC_MdiCloseButton) return visualRect(option->direction, option->rect, closeRect);
        if (subControl == SC_MdiNormalButton) return visualRect(option->direction, option->rect, normalRect);
        if (subControl == SC_MdiMinButton) return visualRect(option->direction, option->rect, minRect);
    }
    return QCommonStyle::subControlRect(control, option, subControl, widget);
}

QStyle::SubControl NoxForgeStyle::hitTestComplexControl(
    ComplexControl control, const QStyleOptionComplex *option,
    const QPoint &position, const QWidget *widget) const
{
    const QList<SubControl> controls = [control] {
        switch (control) {
        case CC_ComboBox:
            return QList<SubControl>{SC_ComboBoxArrow, SC_ComboBoxEditField, SC_ComboBoxFrame};
        case CC_SpinBox:
            return QList<SubControl>{SC_SpinBoxUp, SC_SpinBoxDown, SC_SpinBoxEditField,
                                     SC_SpinBoxFrame};
        case CC_Slider:
            return QList<SubControl>{SC_SliderHandle, SC_SliderGroove};
        case CC_ScrollBar:
            return QList<SubControl>{SC_ScrollBarSlider, SC_ScrollBarSubPage,
                                     SC_ScrollBarAddPage, SC_ScrollBarGroove};
        case CC_ToolButton:
            return QList<SubControl>{SC_ToolButtonMenu, SC_ToolButton};
        default:
            return QList<SubControl>{};
        }
    }();
    for (const SubControl subControl : controls) {
        if (subControlRect(control, option, subControl, widget).contains(position))
            return subControl;
    }
    return QCommonStyle::hitTestComplexControl(control, option, position, widget);
}

QRect NoxForgeStyle::subElementRect(SubElement element, const QStyleOption *option,
                                    const QWidget *widget) const
{
    switch (element) {
    case SE_LineEditContents: {
        const auto *frame = qstyleoption_cast<const QStyleOptionFrame *>(option);
        if (frame && frame->lineWidth == 0) {
            return option->rect.adjusted(4, 2, -4, -2);
        }
        return option->rect.adjusted(8, 4, -8, -4);
    }
    case SE_ComboBoxFocusRect: {
        const int arrowWidth = (option->rect.width() <= 140) ? 22 : 30;
        return visualRect(option->direction, option->rect, option->rect.adjusted(6, 2, -arrowWidth, -2));
    }
    case SE_SliderFocusRect:
        return option->rect.adjusted(1, 1, -1, -1);
    case SE_ComboBoxLayoutItem:
    case SE_SliderLayoutItem:
    case SE_SpinBoxLayoutItem:
        return option->rect;
    case SE_HeaderArrow: {
        const auto *header = qstyleoption_cast<const QStyleOptionHeader *>(option);
        if (!header || header->sortIndicator == QStyleOptionHeader::None) {
            return QRect();
        }
        const int margin = pixelMetric(PM_HeaderMargin, option, widget);
        const int mark = pixelMetric(PM_HeaderMarkSize, option, widget);
        const QRect logicalArrow(
            option->rect.right() - margin - mark + 1,
            option->rect.top() + (option->rect.height() - mark) / 2,
            mark,
            mark);
        return visualRect(option->direction, option->rect, logicalArrow);
    }
    case SE_HeaderLabel: {
        const auto *header = qstyleoption_cast<const QStyleOptionHeader *>(option);
        const int margin = pixelMetric(PM_HeaderMargin, option, widget);
        const bool hasSort = header && header->sortIndicator != QStyleOptionHeader::None;
        const int mark = hasSort ? (pixelMetric(PM_HeaderMarkSize, option, widget) + margin) : 0;
        const QRect logicalLabel = option->rect.adjusted(margin, 2, -(margin + mark), -2);
        return visualRect(option->direction, option->rect, logicalLabel);
    }
    case SE_ItemViewItemText:
    case SE_ItemViewItemDecoration:
    case SE_ItemViewItemCheckIndicator: {
        QRect r = QCommonStyle::subElementRect(element, option, widget);
        if (!r.isEmpty() && option->rect.width() > 24) {
            constexpr int minLead = 7;
            constexpr int minTrail = 5;
            if (option->direction == Qt::RightToLeft) {
                const int leadGap = option->rect.right() - r.right();
                if (leadGap < minLead) {
                    const int shift = minLead - leadGap;
                    r.adjust(0, 0, -shift, 0);
                    if (element != SE_ItemViewItemText) {
                        r.translate(-shift, 0);
                    }
                }
                if (element == SE_ItemViewItemText) {
                    const int trailGap = r.left() - option->rect.left();
                    if (trailGap < minTrail && r.width() > (minTrail - trailGap) + 8) {
                        r.adjust(minTrail - trailGap, 0, 0, 0);
                    }
                }
            } else {
                const int leadGap = r.left() - option->rect.left();
                if (leadGap < minLead) {
                    const int shift = minLead - leadGap;
                    if (element == SE_ItemViewItemText) {
                        r.adjust(shift, 0, 0, 0);
                    } else {
                        r.translate(shift, 0);
                    }
                }
                if (element == SE_ItemViewItemText) {
                    const int trailGap = option->rect.right() - r.right();
                    if (trailGap < minTrail && r.width() > (minTrail - trailGap) + 8) {
                        r.adjust(0, 0, -(minTrail - trailGap), 0);
                    }
                }
            }
        }
        return r;
    }
    default:
        return QCommonStyle::subElementRect(element, option, widget);
    }
}

QIcon NoxForgeStyle::standardIcon(StandardPixmap standardIcon, const QStyleOption *option,
                                  const QWidget *widget) const
{
    const bool obsidian = isObsidianMode(option, widget);
    const bool rtl = option ? (option->direction == Qt::RightToLeft)
                            : (widget && widget->layoutDirection() == Qt::RightToLeft);

    auto makeVectorIcon = [&](auto &&drawGlyph) -> QIcon {
        QIcon icon;
        const QColor normalColor = NP::textPrimary(obsidian);
        const QColor disabledColor = NP::textDisabled(obsidian);
        for (int scale : {1, 2}) {
            const int px = 16 * scale;
            auto renderState = [&](const QColor &color) -> QPixmap {
                QPixmap pm(px, px);
                pm.setDevicePixelRatio(static_cast<qreal>(scale));
                pm.fill(Qt::transparent);
                QPainter p(&pm);
                p.setRenderHint(QPainter::Antialiasing, true);
                drawGlyph(&p, QRect(0, 0, 16, 16), color);
                p.end();
                return pm;
            };
            icon.addPixmap(renderState(normalColor), QIcon::Normal, QIcon::Off);
            icon.addPixmap(renderState(normalColor), QIcon::Active, QIcon::Off);
            icon.addPixmap(renderState(disabledColor), QIcon::Disabled, QIcon::Off);
        }
        return icon;
    };

    switch (standardIcon) {
    case SP_ArrowLeft:
        return makeVectorIcon([](QPainter *p, const QRect &r, const QColor &c) {
            paintArrow(p, r, Qt::LeftArrow, c);
        });
    case SP_ArrowRight:
        return makeVectorIcon([](QPainter *p, const QRect &r, const QColor &c) {
            paintArrow(p, r, Qt::RightArrow, c);
        });
    case SP_ArrowUp:
        return makeVectorIcon([](QPainter *p, const QRect &r, const QColor &c) {
            paintArrow(p, r, Qt::UpArrow, c);
        });
    case SP_ArrowDown:
        return makeVectorIcon([](QPainter *p, const QRect &r, const QColor &c) {
            paintArrow(p, r, Qt::DownArrow, c);
        });
    case SP_ArrowBack:
        return makeVectorIcon([rtl](QPainter *p, const QRect &r, const QColor &c) {
            paintArrow(p, r, rtl ? Qt::RightArrow : Qt::LeftArrow, c);
        });
    case SP_ArrowForward:
        return makeVectorIcon([rtl](QPainter *p, const QRect &r, const QColor &c) {
            paintArrow(p, r, rtl ? Qt::LeftArrow : Qt::RightArrow, c);
        });
    case SP_TitleBarCloseButton:
    case SP_DockWidgetCloseButton:
        return makeVectorIcon([](QPainter *p, const QRect &r, const QColor &c) {
            paintCloseIndicator(p, r, c);
        });
    case SP_TitleBarNormalButton:
        return makeVectorIcon([](QPainter *p, const QRect &r, const QColor &c) {
            p->setPen(QPen(c, 1.4, Qt::SolidLine, Qt::SquareCap, Qt::MiterJoin));
            p->setBrush(Qt::NoBrush);
            const QRect front(r.left() + 3, r.top() + 5, 7, 7);
            p->drawRect(front);
            p->drawLine(r.left() + 6, r.top() + 3, r.left() + 12, r.top() + 3);
            p->drawLine(r.left() + 12, r.top() + 3, r.left() + 12, r.top() + 9);
        });
    case SP_TitleBarMinButton:
        return makeVectorIcon([](QPainter *p, const QRect &r, const QColor &c) {
            p->setPen(QPen(c, 1.6, Qt::SolidLine, Qt::SquareCap));
            p->drawLine(r.left() + 4, r.center().y() + 2, r.right() - 4, r.center().y() + 2);
        });
    case SP_TitleBarMaxButton:
        return makeVectorIcon([](QPainter *p, const QRect &r, const QColor &c) {
            p->setPen(QPen(c, 1.5, Qt::SolidLine, Qt::SquareCap, Qt::MiterJoin));
            p->setBrush(Qt::NoBrush);
            p->drawRect(r.adjusted(4, 4, -4, -4));
        });
    default:
        return QCommonStyle::standardIcon(standardIcon, option, widget);
    }
}

void NoxForgeStyle::drawPrimitive(PrimitiveElement element, const QStyleOption *option,
                                  QPainter *painter, const QWidget *widget) const
{
    const bool obsidian = isObsidianMode(option, widget);
    const QColor accent = activeAccent(option);
    const QColor accentPressed = activeAccentPressed(accent);
    switch (element) {
    case PE_PanelButtonCommand:
    case PE_PanelButtonTool: {
        const auto *button = qstyleoption_cast<const QStyleOptionButton *>(option);
        const bool primary = button && button->features.testFlag(QStyleOptionButton::DefaultButton);
        const bool checked = option->state.testFlag(State_On);
        const bool hoverTarget = option->state.testFlag(State_MouseOver);
        const bool pressTarget = option->state.testFlag(State_Sunken);
        const bool focused = option->state.testFlag(State_HasFocus);
        const qreal hover = motionValue(widget, NoxForgeMotion::Channel::Hover, hoverTarget);
        const qreal press = motionValue(widget, NoxForgeMotion::Channel::Press, pressTarget);
        const bool flat = (button && button->features.testFlag(QStyleOptionButton::Flat))
            || (element == PE_PanelButtonTool && option->state.testFlag(State_AutoRaise));
        if (flat && !primary && !checked && !hoverTarget && !pressTarget && !focused
            && hover <= 0.01 && press <= 0.01) {
            return;
        }
        QColor fill;
        if (primary && enabled(option)) {
            const QColor accentHover = mixedColor(accent, NP::textPrimary(obsidian), 0.14);
            fill = mixedColor(mixedColor(accent, accentHover, hover), accentPressed, press);
        } else if (checked && enabled(option)) {
            const QColor baseChecked = activeSurfaceSelected(accent, obsidian);
            fill = mixedColor(mixedColor(baseChecked, NP::surfaceHover(obsidian), hover * 0.4),
                              NP::surfaceSunken(obsidian), press);
        } else {
            fill = stateSurface(option, hover, press, obsidian);
        }
        const QRect btnRect = (element == PE_PanelButtonTool && option->rect.height() >= 24)
            ? option->rect.adjusted(0, 1, 0, -1) : option->rect;
        const QColor primaryFocusStroke = NP::textPrimary(obsidian);
        QColor stroke = focused
            ? (primary ? primaryFocusStroke : accent)
            : (checked && enabled(option) ? resolvedBorder(obsidian, true) : resolvedBorder(obsidian));
        paintSurface(painter, btnRect, fill, stroke,
                     focused ? NP::focusWidth : NP::borderWidth, focused);
        if (focused && primary && btnRect.width() >= 10 && btnRect.height() >= 10) {
            paintSurface(painter, btnRect.adjusted(2, 2, -2, -2), Qt::transparent,
                         NP::background(obsidian), 1, true);
        }
        if (checked && enabled(option) && !primary && btnRect.width() >= 14 && btnRect.height() >= 14) {
            painter->save();
            painter->setPen(Qt::NoPen);
            painter->setBrush(accent);
            painter->drawRect(btnRect.left() + 6, btnRect.bottom() - 2,
                              qMax(2, btnRect.width() - 12), 2);
            painter->restore();
        }
        return;
    }
    case PE_PanelLineEdit:
    case PE_FrameLineEdit: {
        const auto *frame = qstyleoption_cast<const QStyleOptionFrame *>(option);
        const bool isEnabled = enabled(option);
        if (element == PE_PanelLineEdit && frame && frame->lineWidth == 0) {
            QColor embeddedFill = isEnabled ? NP::background(obsidian) : NP::surface(obsidian);
            if (isEnabled && widget) {
                if (const auto *combo = qobject_cast<const QComboBox *>(widget->parentWidget())) {
                    if (combo->isEditable() && combo->underMouse()) {
                        embeddedFill = NP::surfaceSunken(obsidian);
                    }
                }
            }
            painter->fillRect(option->rect, embeddedFill);
            return;
        }
        const bool focused = option->state.testFlag(State_HasFocus);
        const bool hovered = option->state.testFlag(State_MouseOver);
        const qreal hoverVal = motionValue(widget, NoxForgeMotion::Channel::Hover, hovered);
        const qreal focusVal = motionValue(widget, NoxForgeMotion::Channel::Focus, focused);
        const QColor baseStroke = mixedColor(resolvedBorder(obsidian), NP::edgeHighlight(obsidian), hoverVal);
        const QColor stroke = mixedColor(baseStroke, accent, focusVal);
        const bool useFocusWidth = focused || focusVal >= 0.5;
        paintSurface(painter, option->rect,
                     isEnabled ? NP::background(obsidian) : NP::surface(obsidian),
                     stroke,
                     useFocusWidth ? NP::focusWidth : NP::borderWidth,
                     focused);
        return;
    }
    case PE_PanelMenu:
    case PE_PanelTipLabel:
        paintSurface(painter, option->rect, NP::surfaceOverlay(obsidian), NP::edgeHighlight(obsidian));
        return;
    case PE_FrameMenu:
    case PE_FrameDefaultButton:
        // PE_PanelMenu and PE_PanelButtonCommand already paint crisp rounded outlines;
        // skipping QCommonStyle prevents square legacy bevel frames from bleeding around corners.
        return;
    case PE_PanelMenuBar: {
        const bool active = widget ? widget->isActiveWindow() : option->state.testFlag(State_Active);
        paintMenuBarSurface(painter, option->rect, obsidian, active, resolvedBorder(obsidian), true);
        return;
    }
    case PE_PanelToolBar:
        painter->fillRect(option->rect, NP::surface(obsidian));
        painter->fillRect(QRect(option->rect.left(), option->rect.bottom(),
                                option->rect.width(), 1), resolvedBorder(obsidian));
        return;
    case PE_PanelButtonBevel:
        drawPrimitive(PE_PanelButtonCommand, option, painter, widget);
        return;
    case PE_FrameButtonBevel:
    case PE_FrameButtonTool:
        if (!option->state.testFlag(State_AutoRaise)
            || option->state.testFlag(State_MouseOver)
            || option->state.testFlag(State_Sunken)
            || option->state.testFlag(State_On)) {
            paintSurface(painter, option->rect, Qt::transparent, resolvedBorder(obsidian), NP::borderWidth, false);
        }
        return;
    case PE_FrameGroupBox:
        paintSurface(painter, option->rect, NP::surface(obsidian), resolvedBorder(obsidian));
        return;
    case PE_FrameWindow:
        paintSurface(painter, option->rect, Qt::transparent, resolvedBorder(obsidian), NP::borderWidth, false);
        return;
    case PE_Frame:
        if (qobject_cast<const QAbstractItemView *>(widget)) {
            painter->fillRect(option->rect, NP::background(obsidian));
            painter->fillRect(QRect(option->rect.left(), option->rect.top(),
                                    option->rect.width(), 1), resolvedBorder(obsidian));
            painter->fillRect(QRect(option->rect.left(), option->rect.bottom(),
                                    option->rect.width(), 1), resolvedBorder(obsidian));
        } else {
            paintSurface(painter, option->rect, NP::surface(obsidian), resolvedBorder(obsidian));
        }
        return;
    case PE_PanelItemViewItem: {
        const auto *viewOpt = qstyleoption_cast<const QStyleOptionViewItem *>(option);
        const auto pos = viewOpt ? viewOpt->viewItemPosition : QStyleOptionViewItem::Invalid;
        const bool multiColumn = (pos == QStyleOptionViewItem::Beginning
            || pos == QStyleOptionViewItem::Middle
            || pos == QStyleOptionViewItem::End);
        if (option->state.testFlag(State_Selected)) {
            if (multiColumn) {
                const bool rtl = option->direction == Qt::RightToLeft;
                const bool inTreeWithGutter = qobject_cast<const QTreeView *>(widget) != nullptr
                    && (rtl ? (option->rect.right() < widget->width() - 3) : (option->rect.left() > 2));
                const bool drawRail = (pos == QStyleOptionViewItem::Beginning) && !inTreeWithGutter;
                paintSelectedRowBand(painter, option->rect, option->direction, drawRail,
                                     option->state.testFlag(State_HasFocus), obsidian, accent,
                                     &option->palette, effectiveColorGroup(option));
            } else {
                paintSelectedSurface(painter, option->rect.adjusted(1, 1, -1, -1),
                                     option->direction, option->state.testFlag(State_HasFocus),
                                     obsidian, accent, &option->palette, effectiveColorGroup(option));
            }
        } else if (option->state.testFlag(State_HasFocus)) {
            if (multiColumn) {
                if (option->state.testFlag(State_MouseOver)) {
                    painter->fillRect(option->rect, NP::surfaceHover(obsidian));
                }
                painter->fillRect(QRect(option->rect.left(), option->rect.top(), option->rect.width(), 1), accent);
                painter->fillRect(QRect(option->rect.left(), option->rect.bottom(), option->rect.width(), 1), accent);
            } else {
                paintSurface(painter, option->rect.adjusted(1, 1, -1, -1),
                             option->state.testFlag(State_MouseOver) ? NP::surfaceHover(obsidian) : NP::background(obsidian),
                             accent, NP::focusWidth, true);
            }
        } else if (option->state.testFlag(State_MouseOver)) {
            if (multiColumn) {
                painter->fillRect(option->rect, NP::surfaceHover(obsidian));
            } else {
                paintSurface(painter, option->rect.adjusted(1, 1, -1, -1), NP::surfaceHover(obsidian), resolvedBorder(obsidian));
            }
        }
        return;
    }
    case PE_FrameFocusRect:
        // Owning controls paint their focus once; a second frame creates a neon halo.
        return;
    case PE_IndicatorCheckBox:
    case PE_IndicatorRadioButton:
    case PE_IndicatorItemViewItemCheck: {
        const QRect box = alignedRect(option->direction, Qt::AlignCenter, QSize(16, 16), option->rect);
        const bool radio = element == PE_IndicatorRadioButton;
        const bool isEnabled = enabled(option);
        const bool mixed = option->state.testFlag(State_NoChange);
        const bool checkedTarget = option->state.testFlag(State_On);
        const qreal checkedProgress = mixed ? 1.0
            : motionValue(widget, NoxForgeMotion::Channel::Checked, checkedTarget);
        painter->save();
        painter->setRenderHint(QPainter::Antialiasing);
        const QColor boxStroke = !isEnabled
            ? resolvedBorder(obsidian)
            : (option->state.testFlag(State_HasFocus) ? accent : resolvedBorder(obsidian, true));
        const QColor boxFill = !isEnabled
            ? NP::surface(obsidian)
            : ((option->state.testFlag(State_On) || mixed)
                ? activeSurfaceSelected(accent, obsidian) : NP::background(obsidian));
        painter->setPen(QPen(boxStroke, 1));
        painter->setBrush(boxFill);
        radio
            ? painter->drawEllipse(box.adjusted(1, 1, -1, -1))
            : painter->drawPath(surfacePath(box.adjusted(1, 1, -1, -1),
                                            isEnabled && option->state.testFlag(State_HasFocus), 3));
        if (mixed) {
            painter->setPen(QPen(isEnabled ? NP::cyan() : NP::textDisabled(obsidian), 2, Qt::SolidLine, Qt::SquareCap));
            painter->drawLine(box.left() + 4, box.center().y(), box.right() - 4, box.center().y());
        } else if (checkedProgress > 0.0) {
            QColor indicator = isEnabled ? accent : NP::textDisabled(obsidian);
            indicator.setAlphaF(checkedProgress);
            if (radio) {
                painter->setPen(Qt::NoPen);
                painter->setBrush(indicator);
                const qreal radius = 1.0 + 2.5 * checkedProgress;
                painter->drawEllipse(QRectF(box).center(), radius, radius);
            } else {
                painter->setPen(QPen(indicator, 2, Qt::SolidLine, Qt::SquareCap, Qt::MiterJoin));
                const QPoint start(box.left() + 4, box.center().y());
                const QPoint middle(box.center().x() - 1, box.bottom() - 4);
                const QPoint end(box.right() - 3, box.top() + 4);
                painter->drawLine(start, middle);
                if (checkedProgress > 0.5) {
                    const qreal second = (checkedProgress - 0.5) * 2.0;
                    painter->drawLine(middle, middle + (end - middle) * second);
                }
            }
        }
        painter->restore();
        return;
    }
    case PE_IndicatorHeaderArrow: {
        const auto *header = qstyleoption_cast<const QStyleOptionHeader *>(option);
        if (!header) break;
        const Qt::ArrowType arrow = header->sortIndicator == QStyleOptionHeader::SortDown
            ? Qt::DownArrow : Qt::UpArrow;
        paintArrow(painter, option->rect, arrow,
                   enabled(option) ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian));
        return;
    }
    case PE_IndicatorTabClose:
        if (option->state.testFlag(State_MouseOver))
            paintSurface(painter, option->rect.adjusted(1, 1, -1, -1),
                         option->state.testFlag(State_Sunken) ? activeSurfaceSelected(accent, obsidian)
                                                              : NP::surfaceHover(obsidian),
                         option->state.testFlag(State_HasFocus) ? accent : resolvedBorder(obsidian));
        paintCloseIndicator(painter, option->rect,
                            enabled(option) ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian));
        return;
    case PE_IndicatorBranch: {
        const int midX = option->rect.center().x();
        const int midY = option->rect.center().y();
        painter->save();
        painter->setPen(QPen(NP::outlineMuted(obsidian), 1, Qt::SolidLine));
        if (option->state.testFlag(State_Item)) {
            const int startX = (option->direction == Qt::RightToLeft) ? option->rect.left() : midX;
            const int endX = (option->direction == Qt::RightToLeft) ? midX : option->rect.right();
            painter->drawLine(startX, midY, endX, midY);
        }
        if (option->state.testFlag(State_Sibling)) {
            painter->drawLine(midX, option->rect.top(), midX, option->rect.bottom());
        } else if (option->state.testFlag(State_Item)) {
            painter->drawLine(midX, option->rect.top(), midX, midY);
        }
        if (option->state.testFlag(State_Children)) {
            const bool open = option->state.testFlag(State_Open);
            const Qt::ArrowType arrow = open ? Qt::DownArrow
                : (option->direction == Qt::RightToLeft ? Qt::LeftArrow : Qt::RightArrow);
            const QColor color = option->state.testFlag(State_MouseOver)
                ? accent
                : (enabled(option) ? NP::textSecondary(obsidian) : NP::textDisabled(obsidian));
            paintArrow(painter, option->rect, arrow, color);
        }
        painter->restore();
        return;
    }
    case PE_FrameTabWidget:
    case PE_FrameDockWidget:
        paintSurface(painter, option->rect, NP::surface(obsidian), resolvedBorder(obsidian));
        return;
    case PE_PanelStatusBar:
        painter->fillRect(option->rect, NP::surface(obsidian));
        painter->fillRect(QRect(option->rect.left(), option->rect.top(), option->rect.width(), 1), resolvedBorder(obsidian));
        return;
    case PE_FrameStatusBarItem:
        painter->fillRect(QRect(option->direction == Qt::RightToLeft ? option->rect.left() : option->rect.right(),
                                option->rect.top() + 2, 1, option->rect.height() - 4), NP::outlineMuted(obsidian));
        return;
    case PE_PanelItemViewRow: {
        if (option->state.testFlag(State_Selected)) {
            const bool rtl = option->direction == Qt::RightToLeft;
            const bool atLeadingEdge = !widget
                || (rtl ? (option->rect.right() >= widget->width() - 3) : (option->rect.left() <= 2));
            paintSelectedRowBand(painter, option->rect, option->direction, atLeadingEdge,
                                 option->state.testFlag(State_HasFocus), obsidian, accent,
                                 &option->palette, effectiveColorGroup(option));
        } else if (option->state.testFlag(State_MouseOver)) {
            painter->fillRect(option->rect, NP::surfaceHover(obsidian));
        } else {
            const auto *viewOpt = qstyleoption_cast<const QStyleOptionViewItem *>(option);
            const bool alt = viewOpt && viewOpt->features.testFlag(QStyleOptionViewItem::Alternate);
            painter->fillRect(option->rect, alt ? NP::surface(obsidian) : NP::background(obsidian));
        }
        return;
    }
    case PE_PanelScrollAreaCorner:
        painter->fillRect(option->rect, NP::background(obsidian));
        painter->fillRect(QRect(option->rect.left(), option->rect.top(), option->rect.width(), 1),
                          NP::border(obsidian));
        painter->fillRect(QRect(option->rect.left(), option->rect.top(), 1, option->rect.height()),
                          NP::border(obsidian));
        return;
    case PE_IndicatorDockWidgetResizeHandle: {
        painter->fillRect(option->rect, NP::surface(obsidian));
        const QColor line = option->state.testFlag(State_MouseOver)
            ? NP::edgeHighlight(obsidian)
            : NP::border(obsidian);
        // Qt QDockAreaLayout sets State_Horizontal when the separator bar itself
        // is horizontal (wide & short) and clears it when the separator bar is
        // vertical (narrow & tall, e.g. Dolphin Places sidebar).
        const bool horizontalBar = option->state.testFlag(State_Horizontal);
        const QPoint c = option->rect.center();
        if (horizontalBar) {
            painter->fillRect(QRect(option->rect.left(), c.y(), option->rect.width(), 1), line);
        } else {
            painter->fillRect(QRect(c.x(), option->rect.top(), 1, option->rect.height()), line);
        }
        return;
    }
    case PE_IndicatorToolBarHandle: {
        const QColor grip = NP::borderStrong(obsidian);
        const QPoint c = option->rect.center();
        const bool horizontal = option->state.testFlag(State_Horizontal);
        for (int offset : {-5, 0, 5}) {
            if (horizontal) {
                painter->fillRect(QRect(c.x() - 2, c.y() + offset - 1, 2, 2), grip);
                painter->fillRect(QRect(c.x() + 1, c.y() + offset - 1, 2, 2), grip);
            } else {
                painter->fillRect(QRect(c.x() + offset - 1, c.y() - 2, 2, 2), grip);
                painter->fillRect(QRect(c.x() + offset - 1, c.y() + 1, 2, 2), grip);
            }
        }
        return;
    }
    case PE_IndicatorToolBarSeparator: {
        const bool horizontal = option->state.testFlag(State_Horizontal);
        if (horizontal) {
            painter->fillRect(QRect(option->rect.center().x(), option->rect.top() + 5,
                                    1, qMax(1, option->rect.height() - 10)),
                              NP::border(obsidian));
        } else {
            painter->fillRect(QRect(option->rect.left() + 5, option->rect.center().y(),
                                    qMax(1, option->rect.width() - 10), 1),
                              NP::border(obsidian));
        }
        return;
    }
    case PE_FrameTabBarBase: {
        const auto *base = qstyleoption_cast<const QStyleOptionTabBarBase *>(option);
        const QTabBar::Shape shape = base ? base->shape : QTabBar::RoundedNorth;
        const QColor line = resolvedBorder(obsidian);
        if (shape == QTabBar::RoundedSouth || shape == QTabBar::TriangularSouth) {
            painter->fillRect(QRect(option->rect.left(), option->rect.top(),
                                    option->rect.width(), 1), line);
        } else if (shape == QTabBar::RoundedWest || shape == QTabBar::TriangularWest) {
            painter->fillRect(QRect(option->rect.right(), option->rect.top(),
                                    1, option->rect.height()), line);
        } else if (shape == QTabBar::RoundedEast || shape == QTabBar::TriangularEast) {
            painter->fillRect(QRect(option->rect.left(), option->rect.top(),
                                    1, option->rect.height()), line);
        } else {
            painter->fillRect(QRect(option->rect.left(), option->rect.bottom(),
                                    option->rect.width(), 1), line);
        }
        return;
    }
    case PE_IndicatorProgressChunk:
        paintSurface(painter, option->rect, NP::cyan(), NP::cyan());
        return;
    case PE_IndicatorArrowDown: paintArrow(painter, option->rect, Qt::DownArrow, enabled(option) ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian)); return;
    case PE_IndicatorArrowUp: paintArrow(painter, option->rect, Qt::UpArrow, enabled(option) ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian)); return;
    case PE_IndicatorArrowLeft: paintArrow(painter, option->rect, Qt::LeftArrow, enabled(option) ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian)); return;
    case PE_IndicatorArrowRight: paintArrow(painter, option->rect, Qt::RightArrow, enabled(option) ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian)); return;
    default:
        break;
    }
    QCommonStyle::drawPrimitive(element, option, painter, widget);
}

void NoxForgeStyle::drawControl(ControlElement element, const QStyleOption *option,
                                QPainter *painter, const QWidget *widget) const
{
    const bool obsidian = isObsidianMode(option, widget);
    const QColor accent = activeAccent(option);
    switch (element) {
    case CE_PushButtonLabel: {
        const auto *button = qstyleoption_cast<const QStyleOptionButton *>(option);
        if (!button) break;
        const bool primary = button->features.testFlag(QStyleOptionButton::DefaultButton);
        QStyleOptionButton copy = *button;
        const QColor text = !enabled(option) ? NP::textDisabled(obsidian) : (primary ? NP::accentInk(obsidian) : NP::textPrimary(obsidian));
        copy.palette.setColor(QPalette::ButtonText, text);
        copy.palette.setColor(QPalette::WindowText, text);
        QCommonStyle::drawControl(element, &copy, painter, widget);
        return;
    }
    case CE_CheckBoxLabel:
    case CE_RadioButtonLabel: {
        const auto *button = qstyleoption_cast<const QStyleOptionButton *>(option);
        if (!button) break;
        drawLabelWithPalette(this, element, *button, painter, widget, QPalette::WindowText, obsidian);
        return;
    }
    case CE_TabBarTabLabel: {
        const auto *tab = qstyleoption_cast<const QStyleOptionTab *>(option);
        if (!tab) break;
        drawLabelWithPalette(this, element, *tab, painter, widget, QPalette::WindowText, obsidian);
        return;
    }
    case CE_HeaderLabel: {
        const auto *header = qstyleoption_cast<const QStyleOptionHeader *>(option);
        if (!header) break;
        drawLabelWithPalette(this, element, *header, painter, widget, QPalette::ButtonText, obsidian);
        return;
    }
    case CE_HeaderEmptyArea:
        painter->fillRect(option->rect, NP::surface(obsidian));
        painter->fillRect(QRect(option->rect.left(), option->rect.bottom(),
                                option->rect.width(), 1), NP::border(obsidian));
        return;
    case CE_ComboBoxLabel: {
        const auto *combo = qstyleoption_cast<const QStyleOptionComboBox *>(option);
        if (!combo) break;
        QRect editRect = subControlRect(CC_ComboBox, combo, SC_ComboBoxEditField, widget);
        if (editRect.isEmpty())
            editRect = option->rect.adjusted(8, 1, -30, -1);
        painter->save();
        if (!combo->currentIcon.isNull()) {
            const int iconExtent = qMin(combo->iconSize.isValid() ? combo->iconSize.width() : 16,
                                        qMax(12, editRect.height() - 4));
            const QRect iconRect = visualRect(
                option->direction, editRect,
                QRect(editRect.left(), editRect.center().y() - iconExtent / 2, iconExtent, iconExtent));
            combo->currentIcon.paint(painter, iconRect, Qt::AlignCenter,
                                     enabled(option) ? QIcon::Normal : QIcon::Disabled);
            editRect = option->direction == Qt::RightToLeft
                ? editRect.adjusted(0, 0, -(iconExtent + 6), 0)
                : editRect.adjusted(iconExtent + 6, 0, 0, 0);
        }
        painter->setPen(enabled(option) ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian));
        const QString text = option->fontMetrics.elidedText(combo->currentText, Qt::ElideRight, editRect.width());
        painter->drawText(editRect, Qt::AlignVCenter | Qt::AlignLeading, text);
        painter->restore();
        return;
    }
    case CE_DockWidgetTitle: {
        const auto *dock = qstyleoption_cast<const QStyleOptionDockWidget *>(option);
        if (!dock) break;
        painter->fillRect(option->rect, NP::surfaceSunken(obsidian));
        painter->fillRect(QRect(option->rect.left(), option->rect.bottom(),
                                option->rect.width(), 1), resolvedBorder(obsidian));
        if (enabled(option)) {
            const int railX = option->direction == Qt::RightToLeft
                ? option->rect.right() - NP::activeMarkerWidth + 1 : option->rect.left();
            painter->fillRect(QRect(railX, option->rect.top() + 3,
                                    NP::activeMarkerWidth, qMax(1, option->rect.height() - 6)),
                              accent);
        }
        QRect textRect = subElementRect(SE_DockWidgetTitleBarText, option, widget);
        if (!textRect.isValid() || textRect.isEmpty()) {
            textRect = option->rect;
        }
        textRect = option->direction == Qt::RightToLeft
            ? textRect.adjusted(4, 0, -10, 0)
            : textRect.adjusted(10, 0, -4, 0);
        if (textRect.width() > 0) {
            painter->save();
            painter->setPen(enabled(option) ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian));
            const QString elided = option->fontMetrics.elidedText(dock->title, Qt::ElideRight, textRect.width());
            painter->drawText(textRect, Qt::AlignVCenter | Qt::AlignLeading, elided);
            painter->restore();
        }
        return;
    }
    case CE_RubberBand: {
        QColor fill = accent;
        fill.setAlpha(46);
        const bool notch = option->rect.width() >= 12 && option->rect.height() >= 12;
        paintSurface(painter, option->rect, fill, accent, 1, notch);
        return;
    }
    case CE_ShapedFrame: {
        const auto *frame = qstyleoption_cast<const QStyleOptionFrame *>(option);
        if (!frame) break;
        const int shape = frame->frameShape;
        if (shape == QFrame::HLine) {
            painter->fillRect(QRect(option->rect.left(), option->rect.center().y(),
                                    option->rect.width(), 1), resolvedBorder(obsidian));
            return;
        }
        if (shape == QFrame::VLine) {
            painter->fillRect(QRect(option->rect.center().x(), option->rect.top(),
                                    1, option->rect.height()), resolvedBorder(obsidian));
            return;
        }
        if (shape == QFrame::NoFrame) {
            return;
        }
        paintSurface(painter, option->rect, Qt::transparent, resolvedBorder(obsidian), NP::borderWidth, false);
        return;
    }
    case CE_SizeGrip: {
        const QRect r = option->rect;
        const bool rtl = option->direction == Qt::RightToLeft;
        painter->save();
        painter->setRenderHint(QPainter::Antialiasing);
        for (int i = 0; i < 3; ++i) {
            const int d = 4 + i * 4;
            painter->setPen(QPen(i == 0 ? NP::edgeHighlight(obsidian) : NP::borderStrong(obsidian), 1.5));
            if (rtl) {
                painter->drawLine(r.left() + 2, r.bottom() - d, r.left() + d, r.bottom() - 2);
            } else {
                painter->drawLine(r.right() - d, r.bottom() - 2, r.right() - 2, r.bottom() - d);
            }
        }
        painter->restore();
        return;
    }
    case CE_MenuBarItem: {
        const auto *item = qstyleoption_cast<const QStyleOptionMenuItem *>(option);
        if (!item) break;
        const bool active = widget ? widget->isActiveWindow() : option->state.testFlag(State_Active);
        const bool onBottomRow = !widget || (option->rect.bottom() >= widget->height() - 1);
        paintMenuBarSurface(painter, option->rect, obsidian, active, resolvedBorder(obsidian), onBottomRow);
        if (enabled(option) && (option->state.testFlag(State_Selected) || option->state.testFlag(State_Sunken))) {
            const QRect pill = option->rect.adjusted(2, 2, -2, onBottomRow ? -3 : -2);
            paintSurface(painter, pill,
                         option->state.testFlag(State_Sunken) ? activeSurfaceSelected(accent, obsidian) : NP::surfaceHover(obsidian),
                         option->state.testFlag(State_Sunken) ? accent : resolvedBorder(obsidian));
        }
        painter->save();
        painter->setFont(item->font);
        const QColor textColor = !enabled(option)
            ? NP::textDisabled(obsidian)
            : (active || option->state.testFlag(State_Selected) || option->state.testFlag(State_Sunken)
                ? NP::textPrimary(obsidian) : NP::textSecondary(obsidian));
        painter->setPen(textColor);
        const auto mnemonic = styleHint(SH_UnderlineShortcut, option, widget)
            ? Qt::TextShowMnemonic : Qt::TextHideMnemonic;
        painter->drawText(option->rect.adjusted(8, 0, -8, onBottomRow ? -1 : 0), Qt::AlignCenter | mnemonic, item->text);
        painter->restore();
        return;
    }
    case CE_MenuBarEmptyArea: {
        const bool active = widget ? widget->isActiveWindow() : option->state.testFlag(State_Active);
        paintMenuBarSurface(painter, option->rect, obsidian, active, resolvedBorder(obsidian), true);
        return;
    }
    case CE_MenuEmptyArea:
        painter->fillRect(option->rect, NP::surfaceOverlay(obsidian));
        return;
    case CE_MenuHMargin:
    case CE_MenuVMargin:
        return;
    case CE_MenuTearoff:
        painter->fillRect(option->rect, NP::surfaceOverlay(obsidian));
        painter->fillRect(QRect(option->rect.left() + 8, option->rect.center().y(),
                                qMax(1, option->rect.width() - 16), 1), resolvedBorder(obsidian, true));
        return;
    case CE_MenuScroller: {
        painter->fillRect(option->rect, option->state.testFlag(State_MouseOver)
                              ? NP::surfaceHover(obsidian) : NP::surfaceOverlay(obsidian));
        const Qt::ArrowType arrow = option->state.testFlag(State_DownArrow) ? Qt::DownArrow : Qt::UpArrow;
        paintArrow(painter, option->rect, arrow,
                   enabled(option) ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian));
        return;
    }
    case CE_MenuItem: {
        const auto *item = qstyleoption_cast<const QStyleOptionMenuItem *>(option);
        if (!item) break;
        if (item->menuItemType == QStyleOptionMenuItem::Separator) {
            painter->fillRect(QRect(option->rect.left() + 10, option->rect.center().y(), option->rect.width() - 20, 1), NP::border(obsidian));
            return;
        }
        if (enabled(option) && option->state.testFlag(State_Selected))
            paintSelectedSurface(painter, option->rect.adjusted(3, 2, -3, -2),
                                 option->direction, option->state.testFlag(State_HasFocus), obsidian, accent);
        const bool hasLeading = (item->maxIconWidth > 0)
            || item->menuHasCheckableItems
            || !item->icon.isNull()
            || item->checked
            || item->checkType != QStyleOptionMenuItem::NotCheckable;

        const int iconWidth = std::max({item->maxIconWidth, pixelMetric(PM_SmallIconSize, option, widget), 16});
        const int leadingWidth = hasLeading ? (iconWidth + 8) : 0;
        const int leftOffset = hasLeading ? (6 + leadingWidth + 8) : 14;
        const int rightMargin = (item->menuItemType == QStyleOptionMenuItem::SubMenu) ? 28 : 16;

        if (hasLeading) {
            const QRect leading = visualRect(option->direction, option->rect,
                                             QRect(option->rect.left() + 6, option->rect.top(), leadingWidth, option->rect.height()));
            if (item->checked) {
                QStyleOption check = *option;
                check.rect = alignedRect(option->direction, Qt::AlignCenter, QSize(16, 16), leading);
                check.state |= State_On;
                const PrimitiveElement checkElem =
                    item->checkType == QStyleOptionMenuItem::Exclusive
                        ? PE_IndicatorRadioButton : PE_IndicatorCheckBox;
                drawPrimitive(checkElem, &check, painter, widget);
            } else if (!item->icon.isNull()) {
                const int iconExtent = qMin(iconWidth, qMax(16, leading.height() - 6));
                const QRect iconRect = alignedRect(option->direction, Qt::AlignCenter,
                                                   QSize(iconExtent, iconExtent), leading);
                const QIcon::Mode mode = enabled(option) ? QIcon::Normal : QIcon::Disabled;
                item->icon.paint(painter, iconRect, Qt::AlignCenter, mode);
            }
        }

        const QStringList parts = item->text.split(QLatin1Char('\t'));
        QRect logicalText = option->rect.adjusted(leftOffset, 0, -rightMargin, 0);
        QRect logicalShortcut;
        if (parts.size() > 1 && !parts.value(1).isEmpty()) {
            const int shortcutWidth = option->fontMetrics.horizontalAdvance(parts.value(1));
            logicalShortcut = QRect(logicalText.right() - shortcutWidth + 1,
                                    logicalText.top(), shortcutWidth, logicalText.height());
            logicalText.setRight(qMax(logicalText.left(), logicalShortcut.left() - 16));
        }
        const QRect textRect = visualRect(option->direction, option->rect, logicalText);
        painter->save();
        painter->setFont(item->font);
        painter->setLayoutDirection(option->direction);
        const auto mnemonic = styleHint(SH_UnderlineShortcut, option, widget)
            ? Qt::TextShowMnemonic : Qt::TextHideMnemonic;
        painter->setPen(enabled(option) ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian));
        if (textRect.width() > 0) {
            painter->save();
            painter->setClipRect(textRect);
            const QString labelText = parts.value(0);
            const QString displayText = QFontMetrics(item->font).elidedText(
                labelText, Qt::ElideRight, textRect.width(), mnemonic);
            painter->drawText(textRect, Qt::AlignVCenter | Qt::AlignLeading | mnemonic, displayText);
            painter->restore();
        }
        if (!logicalShortcut.isEmpty()) {
            painter->setPen(enabled(option) ? NP::textSecondary(obsidian) : NP::textDisabled(obsidian));
            painter->drawText(visualRect(option->direction, option->rect, logicalShortcut),
                              Qt::AlignVCenter | Qt::AlignLeading, parts.value(1));
        }
        painter->restore();
        if (item->menuItemType == QStyleOptionMenuItem::SubMenu) {
            const QRect arrow = visualRect(option->direction, option->rect,
                                           QRect(option->rect.right() - 24, option->rect.top(), 20, option->rect.height()));
            paintArrow(painter, arrow, option->direction == Qt::RightToLeft ? Qt::LeftArrow : Qt::RightArrow,
                       enabled(option) ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian));
        }
        return;
    }
    case CE_ProgressBarGroove:
        paintSurface(painter, option->rect, NP::background(obsidian), resolvedBorder(obsidian));
        return;
    case CE_ProgressBarContents: {
        const auto *progress = qstyleoption_cast<const QStyleOptionProgressBar *>(option);
        if (!progress) break;
        const bool busyRequested = progress->minimum == 0 && progress->maximum == 0;
        const bool busy = m_motion.showsBusyIndicator(widget, busyRequested);
        const int span = progress->maximum - progress->minimum;
        const qreal ratio = span > 0 ? qBound(0.0, qreal(progress->progress - progress->minimum) / span, 1.0) : 0.0;
        QRect fill = option->rect.adjusted(2, 2, -2, -2);
        const bool horizontal = option->state.testFlag(State_Horizontal);
        if (busy && horizontal) {
            const int segment = qMax(8, fill.width() / 3);
            const qreal phase = m_motion.busyProgress(widget, true);
            const int travel = qMax(0, fill.width() - segment);
            fill.setLeft(fill.left() + qRound(phase * travel));
            fill.setWidth(segment);
            fill = fill.intersected(option->rect.adjusted(2, 2, -2, -2));
        } else if (busy) {
            const int segment = qMax(8, fill.height() / 3);
            const qreal phase = m_motion.busyProgress(widget, true);
            const int travel = qMax(0, fill.height() - segment);
            fill.setTop(fill.top() + qRound(phase * travel));
            fill.setHeight(segment);
            fill = fill.intersected(option->rect.adjusted(2, 2, -2, -2));
        } else if (busyRequested) {
            return;
        } else if (horizontal) {
            const int amount = qRound(fill.width() * ratio);
            if (amount <= 0) return;
            const bool reverse = progress->invertedAppearance ^ (option->direction == Qt::RightToLeft);
            if (reverse) fill.setLeft(fill.right() - amount + 1);
            else fill.setWidth(amount);
        } else {
            const int amount = qRound(fill.height() * ratio);
            if (amount <= 0) return;
            if (progress->invertedAppearance) fill.setHeight(amount);
            else fill.setTop(fill.bottom() - amount + 1);
        }
        if (fill.width() <= 0 || fill.height() <= 0) return;
        const QColor barColor = enabled(option) ? NP::cyan() : NP::textDisabled(obsidian);
        paintSurface(painter, fill, barColor, barColor);
        return;
    }
    case CE_ProgressBarLabel: {
        const auto *progress = qstyleoption_cast<const QStyleOptionProgressBar *>(option);
        if (!progress || progress->text.isEmpty()) {
            return;
        }
        if (!enabled(option)) {
            painter->save();
            painter->setPen(NP::textDisabled(obsidian));
            painter->drawText(option->rect, Qt::AlignCenter, progress->text);
            painter->restore();
            return;
        }
        const bool busyRequested = progress->minimum == 0 && progress->maximum == 0;
        const bool busy = m_motion.showsBusyIndicator(widget, busyRequested);
        const qint64 span = static_cast<qint64>(progress->maximum) - static_cast<qint64>(progress->minimum);
        const qreal ratio = span > 0
            ? qBound(0.0, qreal(static_cast<qint64>(progress->progress) - progress->minimum) / qreal(span), 1.0)
            : 0.0;
        QRect contentsRect = subElementRect(SE_ProgressBarContents, option, widget).adjusted(2, 2, -2, -2);
        QRect filledRect;
        const bool horizontal = option->state.testFlag(State_Horizontal);
        if (busy && horizontal) {
            const int segment = qMax(8, contentsRect.width() / 3);
            const qreal phase = m_motion.busyProgress(widget, true);
            const int travel = qMax(0, contentsRect.width() - segment);
            filledRect = QRect(contentsRect.left() + qRound(phase * travel), contentsRect.top(),
                               segment, contentsRect.height()).intersected(contentsRect);
        } else if (busy) {
            const int segment = qMax(8, contentsRect.height() / 3);
            const qreal phase = m_motion.busyProgress(widget, true);
            const int travel = qMax(0, contentsRect.height() - segment);
            filledRect = QRect(contentsRect.left(), contentsRect.top() + qRound(phase * travel),
                               contentsRect.width(), segment).intersected(contentsRect);
        } else if (!busyRequested) {
            if (horizontal) {
                const int amount = qRound(contentsRect.width() * ratio);
                if (amount > 0) {
                    const bool reverse = progress->invertedAppearance ^ (option->direction == Qt::RightToLeft);
                    filledRect = reverse
                        ? QRect(contentsRect.right() - amount + 1, contentsRect.top(), amount, contentsRect.height())
                        : QRect(contentsRect.left(), contentsRect.top(), amount, contentsRect.height());
                }
            } else {
                const int amount = qRound(contentsRect.height() * ratio);
                if (amount > 0) {
                    filledRect = progress->invertedAppearance
                        ? QRect(contentsRect.left(), contentsRect.top(), contentsRect.width(), amount)
                        : QRect(contentsRect.left(), contentsRect.bottom() - amount + 1, contentsRect.width(), amount);
                }
            }
        }
        const QRect filledClip = filledRect.intersected(option->rect);
        const QRegion unfilledRegion = QRegion(option->rect).subtracted(QRegion(filledClip));
        painter->save();
        if (!unfilledRegion.isEmpty()) {
            painter->setClipRegion(unfilledRegion);
            painter->setPen(NP::textPrimary(obsidian));
            painter->drawText(option->rect, Qt::AlignCenter, progress->text);
        }
        if (!filledClip.isEmpty()) {
            painter->setClipRect(filledClip);
            painter->setPen(NP::accentInk(obsidian));
            painter->drawText(option->rect, Qt::AlignCenter, progress->text);
        }
        painter->restore();
        return;
    }
    case CE_TabBarTabShape:
    {
        const auto *tab = qstyleoption_cast<const QStyleOptionTab *>(option);
        const QTabBar::Shape shape = tab ? tab->shape : QTabBar::RoundedNorth;
        const bool selected = option->state.testFlag(State_Selected);
        const bool focused = option->state.testFlag(State_HasFocus);
        const bool hoverTarget = option->state.testFlag(State_MouseOver);
        qreal hover = hoverTarget ? 1.0 : 0.0;
        if (const auto *tabBar = qobject_cast<const QTabBar *>(widget)) {
            const int idx = tabBar->tabAt(option->rect.center());
            if (idx >= 0) {
                hover = m_motion.tabHoverValue(widget, idx, hoverTarget);
            }
        }
        const QRect tabRect = option->rect.adjusted(1, 1, -1, -1);
        if (selected) {
            const QColor fill = enabled(option)
                ? activeSurfaceSelected(accent, obsidian) : NP::surface(obsidian);
            const QColor stroke = focused ? accent : resolvedBorder(obsidian, true);
            paintSurface(painter, tabRect, fill, stroke,
                         focused ? NP::focusWidth : NP::borderWidth, focused);
            if (enabled(option) && tabRect.width() >= 14 && tabRect.height() >= 14) {
                painter->save();
                painter->setPen(Qt::NoPen);
                painter->setBrush(accent);
                if (shape == QTabBar::RoundedSouth || shape == QTabBar::TriangularSouth) {
                    painter->drawRect(tabRect.left() + 6, tabRect.top() + 1,
                                      qMax(2, tabRect.width() - 12), 2);
                } else if (shape == QTabBar::RoundedWest || shape == QTabBar::TriangularWest) {
                    painter->drawRect(tabRect.right() - 2, tabRect.top() + 4,
                                      2, qMax(2, tabRect.height() - 8));
                } else if (shape == QTabBar::RoundedEast || shape == QTabBar::TriangularEast) {
                    painter->drawRect(tabRect.left() + 1, tabRect.top() + 4,
                                      2, qMax(2, tabRect.height() - 8));
                } else {
                    painter->drawRect(tabRect.left() + 6, tabRect.bottom() - 2,
                                      qMax(2, tabRect.width() - 12), 2);
                }
                painter->restore();
            }
        } else {
            paintSurface(painter, tabRect,
                         mixedColor(NP::surface(obsidian), NP::surfaceHover(obsidian), hover),
                         focused ? accent : resolvedBorder(obsidian),
                         focused ? NP::focusWidth : NP::borderWidth,
                         focused);
        }
        return;
    }
    case CE_HeaderSection:
        painter->fillRect(option->rect,
                          option->state.testFlag(State_MouseOver)
                              ? NP::surfaceHover(obsidian) : NP::surface(obsidian));
        painter->fillRect(QRect(option->rect.left(), option->rect.bottom(),
                                option->rect.width(), 1), resolvedBorder(obsidian));
        painter->fillRect(QRect(option->direction == Qt::RightToLeft
                                    ? option->rect.left() : option->rect.right(),
                                option->rect.top(), 1, option->rect.height()), resolvedBorder(obsidian));
        return;
    case CE_ToolBar:
        painter->fillRect(option->rect, NP::surface(obsidian));
        painter->fillRect(QRect(option->rect.left(), option->rect.bottom(), option->rect.width(), 1), resolvedBorder(obsidian));
        return;
    case CE_ToolBoxTabShape: {
        const bool selected = option->state.testFlag(State_Selected);
        const bool hovered = option->state.testFlag(State_MouseOver);
        const QColor fill = selected
            ? activeSurfaceSelected(accent, obsidian)
            : (hovered ? NP::surfaceHover(obsidian) : NP::surfaceRaised(obsidian));
        paintSurface(painter, option->rect.adjusted(0, 1, 0, -1), fill,
                     selected ? resolvedBorder(obsidian, true) : resolvedBorder(obsidian),
                     NP::borderWidth, false);
        if (selected && enabled(option)) {
            painter->save();
            painter->setPen(Qt::NoPen);
            painter->setBrush(accent);
            const int railX = option->direction == Qt::RightToLeft
                ? option->rect.right() - NP::activeMarkerWidth + 1 : option->rect.left();
            painter->drawRect(railX, option->rect.top() + 3,
                              NP::activeMarkerWidth, qMax(1, option->rect.height() - 6));
            painter->restore();
        }
        return;
    }
    case CE_ToolBoxTabLabel: {
        const auto *tb = qstyleoption_cast<const QStyleOptionToolBox *>(option);
        if (!tb) break;
        painter->save();
        QFont f = painter->font();
        f.setBold(option->state.testFlag(State_Selected));
        painter->setFont(f);
        painter->setPen(!enabled(option)
                            ? NP::textDisabled(obsidian)
                            : (option->state.testFlag(State_Selected)
                                ? NP::textPrimary(obsidian) : NP::textSecondary(obsidian)));
        QRect textRect = option->rect.adjusted(10, 0, -10, 0);
        if (!tb->icon.isNull()) {
            const int iconSize = pixelMetric(PM_SmallIconSize, option, widget);
            const QRect iconRect = visualRect(
                option->direction, textRect,
                QRect(textRect.left(), textRect.center().y() - iconSize / 2, iconSize, iconSize));
            tb->icon.paint(painter, iconRect, Qt::AlignCenter,
                           enabled(option) ? QIcon::Normal : QIcon::Disabled);
            textRect = option->direction == Qt::RightToLeft
                ? textRect.adjusted(0, 0, -(iconSize + 6), 0)
                : textRect.adjusted(iconSize + 6, 0, 0, 0);
        }
        const auto mnemonic = styleHint(SH_UnderlineShortcut, option, widget)
            ? Qt::TextShowMnemonic : Qt::TextHideMnemonic;
        painter->drawText(textRect, Qt::AlignVCenter | Qt::AlignLeading | mnemonic, tb->text);
        painter->restore();
        return;
    }
    case CE_Splitter: {
        const bool horizontalLayout = option->state.testFlag(State_Horizontal);
        const bool hovered = option->state.testFlag(State_MouseOver);
        const QPoint center = option->rect.center();
        painter->fillRect(option->rect, NP::surface(obsidian));
        const QColor lineColor = hovered ? NP::edgeHighlight(obsidian) : resolvedBorder(obsidian);
        if (horizontalLayout) {
            painter->fillRect(QRect(center.x(), option->rect.top(), 1, option->rect.height()), lineColor);
            if (hovered) {
                painter->fillRect(QRect(center.x(), center.y() - 8, 1, 17), NP::textSecondary(obsidian));
            }
        } else {
            painter->fillRect(QRect(option->rect.left(), center.y(), option->rect.width(), 1), lineColor);
            if (hovered) {
                painter->fillRect(QRect(center.x() - 8, center.y(), 17, 1), NP::textSecondary(obsidian));
            }
        }
        return;
    }
    default:
        break;
    }
    QCommonStyle::drawControl(element, option, painter, widget);
}

void NoxForgeStyle::drawComplexControl(ComplexControl control, const QStyleOptionComplex *option,
                                       QPainter *painter, const QWidget *widget) const
{
    const bool obsidian = isObsidianMode(option, widget);
    const QColor accent = activeAccent(option);
    const QColor accentPressed = activeAccentPressed(accent);
    switch (control) {
    case CC_ComboBox: {
        const bool isEnabled = enabled(option);
        const qreal hover = motionValue(
            widget, NoxForgeMotion::Channel::Hover,
            option->state.testFlag(State_MouseOver));
        const QColor fill = isEnabled
            ? mixedColor(NP::background(obsidian), NP::surfaceSunken(obsidian), hover)
            : NP::surface(obsidian);
        paintSurface(painter, option->rect,
                     fill,
                     option->state.testFlag(State_HasFocus) ? accent : resolvedBorder(obsidian),
                     option->state.testFlag(State_HasFocus) ? NP::focusWidth : NP::borderWidth,
                     option->state.testFlag(State_HasFocus));
        const QRect arrowRect = subControlRect(CC_ComboBox, option, SC_ComboBoxArrow, widget);
        paintArrow(painter, arrowRect, Qt::DownArrow,
                   isEnabled ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian));
        return;
    }
    case CC_SpinBox: {
        const auto *spin = qstyleoption_cast<const QStyleOptionSpinBox *>(option);
        if (!spin) break;
        const bool isEnabled = enabled(option);
        const qreal hover = motionValue(
            widget, NoxForgeMotion::Channel::Hover,
            option->state.testFlag(State_MouseOver));
        const bool focused = option->state.testFlag(State_HasFocus);
        const QColor fill = isEnabled
            ? mixedColor(NP::background(obsidian), NP::surfaceSunken(obsidian), hover)
            : NP::surface(obsidian);
        paintSurface(painter, option->rect,
                     fill,
                     focused ? accent : resolvedBorder(obsidian),
                     focused ? NP::focusWidth : NP::borderWidth,
                     focused);
        const QRect up = subControlRect(CC_SpinBox, option, SC_SpinBoxUp, widget);
        const QRect down = subControlRect(CC_SpinBox, option, SC_SpinBoxDown, widget);
        const bool upEnabled = isEnabled && spin->stepEnabled.testFlag(QAbstractSpinBox::StepUpEnabled);
        const bool downEnabled = isEnabled && spin->stepEnabled.testFlag(QAbstractSpinBox::StepDownEnabled);
        const bool upActive = spin->activeSubControls.testFlag(SC_SpinBoxUp);
        const bool downActive = spin->activeSubControls.testFlag(SC_SpinBoxDown);
        const bool sunken = option->state.testFlag(State_Sunken);
        const bool mouseOver = option->state.testFlag(State_MouseOver);

        if ((upEnabled && upActive && (mouseOver || sunken))
            || (downEnabled && downActive && (mouseOver || sunken))) {
            painter->save();
            const qreal inset = focused ? NP::focusWidth : NP::borderWidth;
            painter->setClipPath(surfacePath(QRectF(option->rect).adjusted(inset, inset, -inset, -inset), focused));
            if (upEnabled && upActive && (mouseOver || sunken)) {
                painter->fillRect(up.adjusted(1, 1, -1, 0),
                                  sunken ? activeSurfaceSelected(accent, obsidian) : NP::surfaceHover(obsidian));
            }
            if (downEnabled && downActive && (mouseOver || sunken)) {
                painter->fillRect(down.adjusted(1, 0, -1, -1),
                                  sunken ? activeSurfaceSelected(accent, obsidian) : NP::surfaceHover(obsidian));
            }
            painter->restore();
        }
        const int separatorX = option->direction == Qt::RightToLeft
            ? qMax(up.right(), down.right()) + 1 : qMin(up.left(), down.left());
        painter->fillRect(QRect(separatorX, option->rect.top() + 2, 1,
                                option->rect.height() - 4), resolvedBorder(obsidian));
        painter->fillRect(QRect(up.left() + 1, up.bottom(), qMax(1, up.width() - 2), 1),
                          resolvedBorder(obsidian));
        const QColor upColor = !upEnabled ? NP::textDisabled(obsidian)
            : (upActive && sunken ? accent : NP::textPrimary(obsidian));
        paintArrow(painter, up, Qt::UpArrow, upColor);
        const QColor downColor = !downEnabled ? NP::textDisabled(obsidian)
            : (downActive && sunken ? accent : NP::textPrimary(obsidian));
        paintArrow(painter, down, Qt::DownArrow, downColor);
        return;
    }
    case CC_GroupBox: {
        const auto *group = qstyleoption_cast<const QStyleOptionGroupBox *>(option);
        if (!group) break;
        const QRect frame = subControlRect(CC_GroupBox, option, SC_GroupBoxFrame, widget);
        const bool hasHeader = !group->text.isEmpty() || group->subControls.testFlag(SC_GroupBoxCheckBox);
        paintSurface(painter, frame.adjusted(0, hasHeader ? 6 : 0, 0, 0),
                     NP::surface(obsidian), resolvedBorder(obsidian));
        if (!group->text.isEmpty()) {
            const QRect label = subControlRect(CC_GroupBox, option, SC_GroupBoxLabel, widget);
            painter->fillRect(label.adjusted(-6, 0, 6, 0), NP::surface(obsidian));
            painter->save();
            painter->setPen(enabled(option) ? NP::textSecondary(obsidian) : NP::textDisabled(obsidian));
            const auto mnemonic = styleHint(SH_UnderlineShortcut, option, widget)
                ? Qt::TextShowMnemonic : Qt::TextHideMnemonic;
            painter->drawText(label, group->textAlignment | Qt::AlignVCenter | mnemonic, group->text);
            painter->restore();
        }
        if (group->subControls.testFlag(SC_GroupBoxCheckBox)) {
            QStyleOption check = *option;
            check.rect = subControlRect(CC_GroupBox, option, SC_GroupBoxCheckBox, widget);
            drawPrimitive(PE_IndicatorCheckBox, &check, painter, widget);
        }
        return;
    }
    case CC_Slider: {
        const auto *slider = qstyleoption_cast<const QStyleOptionSlider *>(option);
        if (!slider) break;
        const QRect groove = subControlRect(CC_Slider, option, SC_SliderGroove, widget);
        const QRect handle = subControlRect(CC_Slider, option, SC_SliderHandle, widget);
        QRect highlight;
        if (slider->orientation == Qt::Horizontal) {
            highlight = slider->upsideDown
                ? QRect(handle.center().x(), groove.top(), groove.right() - handle.center().x() + 1, groove.height())
                : QRect(groove.left(), groove.top(), handle.center().x() - groove.left() + 1, groove.height());
        } else {
            highlight = slider->upsideDown
                ? QRect(groove.left(), handle.center().y(), groove.width(), groove.bottom() - handle.center().y() + 1)
                : QRect(groove.left(), groove.top(), groove.width(), handle.center().y() - groove.top() + 1);
        }
        const bool focused = option->state.testFlag(State_HasFocus);
        const bool hoverTarget = option->state.testFlag(State_MouseOver);
        const qreal hovered = motionValue(
            widget, NoxForgeMotion::Channel::Hover, hoverTarget);
        const bool isEnabled = enabled(option);
        const QColor activeFill = isEnabled ? accent : NP::textDisabled(obsidian);
        painter->save();
        painter->setRenderHint(QPainter::Antialiasing);
        painter->setPen(Qt::NoPen);
        painter->setBrush(NP::borderStrong(obsidian));
        painter->drawRoundedRect(groove, 3, 3);
        painter->setBrush(activeFill);
        painter->drawRoundedRect(highlight, 3, 3);
        if (slider->tickPosition != QSlider::NoTicks && slider->maximum > slider->minimum) {
            const int interval = slider->tickInterval > 0
                ? slider->tickInterval
                : qMax(1, (slider->maximum - slider->minimum) / 10);
            const bool horizontal = slider->orientation == Qt::Horizontal;
            const int span = horizontal ? groove.width() : groove.height();
            for (int v = slider->minimum; v <= slider->maximum; v += interval) {
                const int offset = sliderPositionFromValue(
                    slider->minimum, slider->maximum, v, span, slider->upsideDown);
                const bool passed = v <= slider->sliderPosition;
                painter->setPen(QPen(passed && isEnabled ? accent : NP::outlineMuted(obsidian), 1));
                if (horizontal) {
                    const int tx = groove.left() + offset;
                    if (slider->tickPosition & QSlider::TicksAbove) {
                        painter->drawLine(tx, qMax(option->rect.top(), groove.top() - 5), tx, groove.top() - 2);
                    }
                    if (slider->tickPosition & QSlider::TicksBelow) {
                        painter->drawLine(tx, groove.bottom() + 2, tx, qMin(option->rect.bottom(), groove.bottom() + 5));
                    }
                } else {
                    const int ty = groove.top() + offset;
                    if (slider->tickPosition & QSlider::TicksLeft) {
                        painter->drawLine(qMax(option->rect.left(), groove.left() - 5), ty, groove.left() - 2, ty);
                    }
                    if (slider->tickPosition & QSlider::TicksRight) {
                        painter->drawLine(groove.right() + 2, ty, qMin(option->rect.right(), groove.right() + 5), ty);
                    }
                }
            }
            painter->setPen(Qt::NoPen);
        }
        painter->setBrush(!isEnabled
                              ? NP::textDisabled(obsidian)
                              : (focused
                                  ? accent
                                  : mixedColor(NP::textPrimary(obsidian), accent, hovered)));
        painter->drawEllipse(handle.adjusted(2, 2, -2, -2));
        if (focused && isEnabled) {
            painter->setPen(QPen(accent, NP::focusWidth));
            painter->setBrush(Qt::NoBrush);
            painter->drawEllipse(handle);
        }
        painter->restore();
        return;
    }
    case CC_Dial: {
        const auto *dial = qstyleoption_cast<const QStyleOptionSlider *>(option);
        if (!dial) break;
        const int side = qMin(option->rect.width(), option->rect.height());
        const QRectF dialRect(
            option->rect.center().x() - side / 2.0 + 4.0,
            option->rect.center().y() - side / 2.0 + 4.0,
            qMax(8.0, side - 8.0),
            qMax(8.0, side - 8.0));
        const qreal span = qMax(1, dial->maximum - dial->minimum);
        const qreal ratio = qBound(0.0, qreal(dial->sliderPosition - dial->minimum) / span, 1.0);
        const bool focused = option->state.testFlag(State_HasFocus);
        const qreal hovered = motionValue(widget, NoxForgeMotion::Channel::Hover,
                                          option->state.testFlag(State_MouseOver));

        painter->save();
        painter->setRenderHint(QPainter::Antialiasing);

        // 270-degree outer track arc (from 225 deg clockwise to -45 deg)
        painter->setPen(QPen(NP::borderStrong(obsidian), 3.0, Qt::SolidLine, Qt::RoundCap));
        painter->setBrush(Qt::NoBrush);
        painter->drawArc(dialRect, 225 * 16, -270 * 16);

        // Active accent value arc
        if (ratio > 0.001) {
            painter->setPen(QPen(enabled(option) ? accent : NP::textDisabled(obsidian),
                                 3.0, Qt::SolidLine, Qt::RoundCap));
            painter->drawArc(dialRect, 225 * 16, -qRound(270.0 * 16.0 * ratio));
        }

        // Machined center knob
        const QRectF inner = dialRect.adjusted(4.5, 4.5, -4.5, -4.5);
        painter->setBrush(mixedColor(NP::surfaceRaised(obsidian), NP::surfaceHover(obsidian), hovered));
        painter->setPen(QPen(focused ? accent : NP::border(obsidian),
                             focused ? NP::focusWidth : NP::borderWidth));
        painter->drawEllipse(inner);

        // Precision indicator needle
        const qreal angleDeg = 225.0 - 270.0 * ratio;
        const qreal angleRad = angleDeg * 3.14159265358979323846 / 180.0;
        const QPointF center = inner.center();
        const qreal rInner = inner.width() * 0.18;
        const qreal rOuter = inner.width() * 0.42;
        const QPointF p1(center.x() + std::cos(angleRad) * rInner,
                         center.y() - std::sin(angleRad) * rInner);
        const QPointF p2(center.x() + std::cos(angleRad) * rOuter,
                         center.y() - std::sin(angleRad) * rOuter);
        painter->setPen(QPen(enabled(option) ? accent : NP::textDisabled(obsidian),
                             2.0, Qt::SolidLine, Qt::RoundCap));
        painter->drawLine(p1, p2);

        // Optional radial notch ticks
        if (dial->subControls.testFlag(SC_DialTickmarks)) {
            const int notches = 9;
            const qreal rTick1 = dialRect.width() * 0.50 + 1.0;
            const qreal rTick2 = rTick1 + 2.5;
            painter->setPen(QPen(NP::outlineMuted(obsidian), 1.0));
            for (int i = 0; i < notches; ++i) {
                const qreal a = (225.0 - 270.0 * (qreal(i) / (notches - 1))) * 3.14159265358979323846 / 180.0;
                painter->drawLine(
                    QPointF(center.x() + std::cos(a) * rTick1, center.y() - std::sin(a) * rTick1),
                    QPointF(center.x() + std::cos(a) * rTick2, center.y() - std::sin(a) * rTick2));
            }
        }
        painter->restore();
        return;
    }
    case CC_MdiControls: {
        for (const SubControl sub : {SC_MdiMinButton, SC_MdiNormalButton, SC_MdiCloseButton}) {
            if (!option->subControls.testFlag(sub)) continue;
            const QRect btnRect = subControlRect(CC_MdiControls, option, sub, widget);
            if (btnRect.isEmpty()) continue;
            const bool active = option->activeSubControls.testFlag(sub);
            const bool hovered = active && option->state.testFlag(State_MouseOver);
            const bool pressed = active && option->state.testFlag(State_Sunken);
            const bool isClose = (sub == SC_MdiCloseButton);
            QColor fill = NP::surfaceRaised(obsidian);
            QColor glyph = enabled(option) ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian);
            if (isClose && (hovered || pressed)) {
                fill = NP::negative(obsidian);
                glyph = NP::accentInk(obsidian);
            } else if (pressed) {
                fill = activeSurfaceSelected(accent, obsidian);
            } else if (hovered) {
                fill = NP::surfaceHover(obsidian);
            }
            paintSurface(painter, btnRect.adjusted(1, 1, -1, -1), fill,
                         hovered ? (isClose ? NP::negative(obsidian) : accent) : NP::border(obsidian));
            paintTitleButtonGlyph(painter, btnRect, sub, glyph);
        }
        return;
    }
    case CC_TitleBar: {
        const auto *tb = qstyleoption_cast<const QStyleOptionTitleBar *>(option);
        if (!tb) break;
        const bool isActive = tb->titleBarState & Qt::WindowActive;
        painter->fillRect(option->rect, NP::surfaceSunken(obsidian));
        painter->fillRect(QRect(option->rect.left(), option->rect.bottom(),
                                option->rect.width(), 1), NP::border(obsidian));
        if (isActive) {
            const int railX = option->direction == Qt::RightToLeft
                ? option->rect.right() - NP::activeMarkerWidth + 1 : option->rect.left();
            painter->fillRect(QRect(railX, option->rect.top() + 2,
                                    NP::activeMarkerWidth, qMax(1, option->rect.height() - 4)),
                              accent);
        }
        QRect labelRect = subControlRect(CC_TitleBar, tb, SC_TitleBarLabel, widget);
        if (isActive && !labelRect.isEmpty()) {
            const int pad = NP::activeMarkerWidth + 2;
            if (option->direction == Qt::RightToLeft) {
                labelRect.adjust(0, 0, -pad, 0);
            } else {
                labelRect.adjust(pad, 0, 0, 0);
            }
        }
        if (!labelRect.isEmpty() && labelRect.width() > 0) {
            painter->save();
            painter->setPen(isActive ? NP::textPrimary(obsidian) : NP::textSecondary(obsidian));
            const QString elided = option->fontMetrics.elidedText(tb->text, Qt::ElideRight, labelRect.width());
            painter->drawText(labelRect, Qt::AlignVCenter | Qt::AlignLeading, elided);
            painter->restore();
        }
        for (const SubControl sub : {SC_TitleBarMinButton, SC_TitleBarMaxButton,
                                     SC_TitleBarNormalButton, SC_TitleBarShadeButton,
                                     SC_TitleBarUnshadeButton, SC_TitleBarCloseButton}) {
            if (!tb->subControls.testFlag(sub)) continue;
            const QRect btnRect = subControlRect(CC_TitleBar, tb, sub, widget);
            if (btnRect.isEmpty()) continue;
            const bool over = tb->activeSubControls.testFlag(sub) && option->state.testFlag(State_MouseOver);
            const bool down = tb->activeSubControls.testFlag(sub) && option->state.testFlag(State_Sunken);
            const bool isClose = (sub == SC_TitleBarCloseButton);
            QColor fill = NP::surfaceRaised(obsidian);
            QColor glyph = isActive ? NP::textPrimary(obsidian) : NP::textSecondary(obsidian);
            if (isClose && (over || down)) {
                fill = NP::negative(obsidian);
                glyph = NP::accentInk(obsidian);
            } else if (down) {
                fill = activeSurfaceSelected(accent, obsidian);
            } else if (over) {
                fill = NP::surfaceHover(obsidian);
            }
            paintSurface(painter, btnRect.adjusted(1, 1, -1, -1), fill,
                         over ? (isClose ? NP::negative(obsidian) : accent) : NP::border(obsidian));
            paintTitleButtonGlyph(painter, btnRect, sub, glyph);
        }
        return;
    }
    case CC_ScrollBar: {
        const QRect slider = subControlRect(CC_ScrollBar, option, SC_ScrollBarSlider, widget);
        const auto *scroll = qstyleoption_cast<const QStyleOptionSlider *>(option);
        if (!scroll) break;
        QRect visualSlider = slider;
        if (scroll->orientation == Qt::Horizontal) {
            visualSlider.setHeight(qMin(6, slider.height()));
            visualSlider.moveCenter(QPoint(slider.center().x(), option->rect.center().y()));
        } else {
            visualSlider.setWidth(qMin(6, slider.width()));
            visualSlider.moveCenter(QPoint(option->rect.center().x(), slider.center().y()));
        }
        painter->fillRect(option->rect, NP::background(obsidian));
        const qreal hover = motionValue(
            widget, NoxForgeMotion::Channel::Hover,
            option->state.testFlag(State_MouseOver));
        const qreal active = motionValue(
            widget, NoxForgeMotion::Channel::Press,
            option->state.testFlag(State_Sunken));
        painter->save();
        painter->setRenderHint(QPainter::Antialiasing);
        painter->setPen(Qt::NoPen);
        painter->setBrush(mixedColor(
            mixedColor(resolvedBorder(obsidian), accent, hover), accentPressed, active));
        painter->drawRoundedRect(visualSlider, 3, 3);
        painter->restore();
        return;
    }
    case CC_ToolButton: {
        const auto *tool = qstyleoption_cast<const QStyleOptionToolButton *>(option);
        if (!tool) break;
        drawPrimitive(PE_PanelButtonTool, option, painter, widget);
        QStyleOptionToolButton label = *tool;
        label.rect = subControlRect(CC_ToolButton, option, SC_ToolButton, widget);
        if (label.text.isEmpty() && !label.icon.isNull()
            && label.toolButtonStyle == Qt::ToolButtonTextBesideIcon) {
            label.toolButtonStyle = Qt::ToolButtonIconOnly;
        }
        const QColor textColor = enabled(option) ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian);
        label.palette.setColor(QPalette::ButtonText, textColor);
        label.palette.setColor(QPalette::WindowText, textColor);
        QCommonStyle::drawControl(CE_ToolButtonLabel, &label, painter, widget);
        if (tool->features.testFlag(QStyleOptionToolButton::Menu)
            || tool->features.testFlag(QStyleOptionToolButton::MenuButtonPopup)
            || tool->features.testFlag(QStyleOptionToolButton::HasMenu)) {
            paintArrow(painter, subControlRect(CC_ToolButton, option, SC_ToolButtonMenu, widget),
                       Qt::DownArrow, enabled(option) ? NP::textPrimary(obsidian) : NP::textDisabled(obsidian));
        }
        return;
    }
    default:
        break;
    }
    QCommonStyle::drawComplexControl(control, option, painter, widget);
}
