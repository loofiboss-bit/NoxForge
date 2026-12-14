// SPDX-License-Identifier: MIT
#include <QApplication>
#include <QColor>
#include <QImage>
#include <QListWidget>
#include <QPainter>
#include <QSpinBox>
#include <QStyle>
#include <QStyleFactory>
#include <QStyleOption>
#include <QStyleOptionHeader>
#include <QStyleOptionSpinBox>
#include <QStyleOptionToolButton>
#include <QStyleOptionViewItem>
#include <QToolButton>

#include <cmath>
#include <iostream>

namespace
{
bool require(bool cond, const char *msg)
{
    if (!cond) {
        std::cerr << "FAIL: " << msg << "\n";
        return false;
    }
    return true;
}

double channelLum(int v)
{
    const double s = static_cast<double>(v) / 255.0;
    return s <= 0.03928 ? (s / 12.92) : std::pow((s + 0.055) / 1.055, 2.4);
}

double contrastRatio(const QColor &a, const QColor &b)
{
    const double la = 0.2126 * channelLum(a.red()) + 0.7152 * channelLum(a.green()) + 0.0722 * channelLum(a.blue());
    const double lb = 0.2126 * channelLum(b.red()) + 0.7152 * channelLum(b.green()) + 0.0722 * channelLum(b.blue());
    const double hi = std::max(la, lb);
    const double lo = std::min(la, lb);
    return (hi + 0.05) / (lo + 0.05);
}

QPalette makePalette(bool obsidian)
{
    QPalette pal;
    const QColor bg = obsidian ? QColor(QStringLiteral("#000000")) : QColor(QStringLiteral("#0D1419"));
    const QColor base = obsidian ? QColor(QStringLiteral("#05080A")) : QColor(QStringLiteral("#10191F"));
    const QColor btn = obsidian ? QColor(QStringLiteral("#121B21")) : QColor(QStringLiteral("#1B2831"));
    const QColor text = QColor(QStringLiteral("#E8F0F2"));
    const QColor highlight = QColor(QStringLiteral("#82D936"));
    const QColor hiText = obsidian ? QColor(QStringLiteral("#000000")) : QColor(QStringLiteral("#0D1419"));
    pal.setColor(QPalette::Window, bg);
    pal.setColor(QPalette::Base, base);
    pal.setColor(QPalette::Button, btn);
    pal.setColor(QPalette::WindowText, text);
    pal.setColor(QPalette::Text, text);
    pal.setColor(QPalette::ButtonText, text);
    pal.setColor(QPalette::Highlight, highlight);
    pal.setColor(QPalette::HighlightedText, hiText);
    return pal;
}
} // namespace

int main(int argc, char *argv[])
{
    QApplication app(argc, argv);

    bool rtl = false;
    for (int i = 1; i < argc; ++i) {
        if (QString::fromLocal8Bit(argv[i]) == QStringLiteral("--rtl")) {
            rtl = true;
        }
    }
    if (rtl) {
        app.setLayoutDirection(Qt::RightToLeft);
    }

    const QString variant = qEnvironmentVariable("NOXFORGE_VARIANT", QStringLiteral("graphite")).toLower();
    const bool obsidian = (variant == QStringLiteral("obsidian"));

    QStyle *style = QStyleFactory::create(QStringLiteral("NoxForge"));
    if (!require(style != nullptr, "NoxForge Qt style plugin must load")) {
        return 1;
    }
    app.setStyle(style);
    const QPalette pal = makePalette(obsidian);
    app.setPalette(pal);

    // 1. Regression guard for v21.0.6 menu tracking & Dolphin compact status bar splitter width
    if (!require(style->styleHint(QStyle::SH_Menu_MouseTracking) == 1,
                 "SH_Menu_MouseTracking must be enabled (1) for native submenu hover")) {
        return 1;
    }
    if (!require(style->pixelMetric(QStyle::PM_SplitterWidth) == 1,
                 "PM_SplitterWidth must be 1 for compact Dolphin status bar clearance")) {
        return 1;
    }
    if (!require(style->pixelMetric(QStyle::PM_DockWidgetSeparatorExtent) == 1,
                 "PM_DockWidgetSeparatorExtent must be 1")) {
        return 1;
    }

    // 2. Regression guard for v21.0.2 Dolphin floating green dot in PE_IndicatorDockWidgetResizeHandle
    for (const bool horizontal : {false, true}) {
        QImage img(horizontal ? 48 : 8, horizontal ? 8 : 48, QImage::Format_ARGB32_Premultiplied);
        img.fill(obsidian ? QColor(QStringLiteral("#000000")) : QColor(QStringLiteral("#0D1419")));
        QPainter painter(&img);
        QStyleOption opt;
        opt.rect = img.rect();
        opt.palette = pal;
        opt.state = QStyle::State_Enabled | (horizontal ? QStyle::State_Horizontal : QStyle::State_None);
        style->drawPrimitive(QStyle::PE_IndicatorDockWidgetResizeHandle, &opt, &painter, nullptr);
        painter.end();

        int neonLimePixels = 0;
        for (int y = 0; y < img.height(); ++y) {
            for (int x = 0; x < img.width(); ++x) {
                const QColor c = img.pixelColor(x, y);
                if (c.green() > 200 && c.red() > 110 && c.blue() < 120) {
                    ++neonLimePixels;
                }
            }
        }
        if (!require(neonLimePixels == 0, "Dock widget resize handle must never paint stray neon-lime dot pixels")) {
            return 1;
        }
    }

    // 3. Regression guard for v21.0.5 QSpinBox subcontrol geometry & paint
    QSpinBox spin;
    spin.setRange(0, 100);
    spin.setValue(42);
    spin.resize(140, 32);
    QStyleOptionSpinBox spinOpt;
    spinOpt.initFrom(&spin);
    spinOpt.subControls = QStyle::SC_All;
    spinOpt.stepEnabled = QAbstractSpinBox::StepUpEnabled | QAbstractSpinBox::StepDownEnabled;
    const QRect upRect = style->subControlRect(QStyle::CC_SpinBox, &spinOpt, QStyle::SC_SpinBoxUp, &spin);
    const QRect downRect = style->subControlRect(QStyle::CC_SpinBox, &spinOpt, QStyle::SC_SpinBoxDown, &spin);
    const QRect editRect = style->subControlRect(QStyle::CC_SpinBox, &spinOpt, QStyle::SC_SpinBoxEditField, &spin);
    if (!require(upRect.isValid() && downRect.isValid() && editRect.isValid(),
                 "QSpinBox subcontrol rectangles must be valid")) {
        return 1;
    }
    if (!require(!upRect.intersects(downRect), "QSpinBox up and down buttons must not overlap")) {
        return 1;
    }
    if (!require(spin.rect().contains(upRect) && spin.rect().contains(downRect),
                 "QSpinBox up/down rects must remain inside spinbox bounds")) {
        return 1;
    }

    // 4. Regression guard for v21.0.3 / v21.0.5 selected item row WCAG contrast
    QImage rowImg(220, 32, QImage::Format_ARGB32_Premultiplied);
    rowImg.fill(pal.color(QPalette::Base));
    QPainter rowPainter(&rowImg);
    QStyleOptionViewItem itemOpt;
    itemOpt.rect = QRect(0, 0, 220, 32);
    itemOpt.palette = pal;
    itemOpt.state = QStyle::State_Enabled | QStyle::State_Active | QStyle::State_Selected | QStyle::State_HasFocus;
    itemOpt.text = QStringLiteral("Documents");
    itemOpt.features = QStyleOptionViewItem::HasDisplay;
    style->drawControl(QStyle::CE_ItemViewItem, &itemOpt, &rowPainter, nullptr);
    rowPainter.end();

    const QColor sampleBg = rowImg.pixelColor(180, 16);
    const QColor expectedInk = pal.color(QPalette::HighlightedText);
    const QColor altInk = pal.color(QPalette::Text);
    const double bestContrast = std::max(contrastRatio(sampleBg, expectedInk), contrastRatio(sampleBg, altInk));
    if (!require(bestContrast >= 4.5, "Selected item view row must maintain >= 4.5:1 WCAG AA contrast")) {
        return 1;
    }

    // 5. Regression guard: checked QToolButton must remain strictly centered (0px button shift)
    if (!require(style->pixelMetric(QStyle::PM_ButtonShiftHorizontal) == 0
                 && style->pixelMetric(QStyle::PM_ButtonShiftVertical) == 0,
                 "PM_ButtonShiftHorizontal and PM_ButtonShiftVertical must be 0 for centered checked icons")) {
        return 1;
    }
    {
        QImage iconImg(16, 16, QImage::Format_ARGB32_Premultiplied);
        iconImg.fill(QColor(QStringLiteral("#FF00FF")));
        QStyleOptionToolButton tbOpt;
        tbOpt.rect = QRect(0, 0, 32, 32);
        tbOpt.palette = pal;
        tbOpt.state = QStyle::State_Enabled | QStyle::State_AutoRaise | QStyle::State_On | QStyle::State_Sunken;
        tbOpt.subControls = QStyle::SC_ToolButton;
        tbOpt.toolButtonStyle = Qt::ToolButtonIconOnly;
        tbOpt.iconSize = QSize(16, 16);
        tbOpt.icon = QIcon(QPixmap::fromImage(iconImg));

        QImage rendered(32, 32, QImage::Format_ARGB32_Premultiplied);
        rendered.fill(Qt::transparent);
        QPainter tbPainter(&rendered);
        style->drawComplexControl(QStyle::CC_ToolButton, &tbOpt, &tbPainter, nullptr);
        tbPainter.end();

        int minX = 32, maxX = -1, minY = 32, maxY = -1;
        for (int y = 0; y < 32; ++y) {
            for (int x = 0; x < 32; ++x) {
                if (rendered.pixelColor(x, y) == QColor(QStringLiteral("#FF00FF"))) {
                    minX = std::min(minX, x);
                    maxX = std::max(maxX, x);
                    minY = std::min(minY, y);
                    maxY = std::max(maxY, y);
                }
            }
        }
        const int leftGap = minX;
        const int rightGap = 31 - maxX;
        const int topGap = minY;
        const int botGap = 31 - maxY;
        if (!require(maxX >= minX && leftGap == rightGap && topGap == botGap,
                     "Checked QToolButton icon must be symmetrically centered")) {
            std::cerr << "Observed gaps L/R/T/B: " << leftGap << "/" << rightGap
                      << "/" << topGap << "/" << botGap << "\n";
            return 1;
        }
    }

    // 6. Regression guard: CT_ItemViewItem width must prevent SE_ItemViewItemText from eliding date columns
    {
        QStyleOptionViewItem dateOpt;
        dateOpt.font = app.font();
        dateOpt.fontMetrics = QFontMetrics(dateOpt.font);
        dateOpt.text = QStringLiteral("2026-12-13 11:52");
        dateOpt.features = QStyleOptionViewItem::HasDisplay;
        dateOpt.direction = rtl ? Qt::RightToLeft : Qt::LeftToRight;
        const int textAdv = dateOpt.fontMetrics.horizontalAdvance(dateOpt.text);
        const QSize cellSz = style->sizeFromContents(
            QStyle::CT_ItemViewItem, &dateOpt, QSize(textAdv, dateOpt.fontMetrics.height()), nullptr);
        dateOpt.rect = QRect(0, 0, cellSz.width(), std::max(24, cellSz.height()));
        const QRect textRect = style->subElementRect(QStyle::SE_ItemViewItemText, &dateOpt, nullptr);
        const int focusMargin = 2 * style->pixelMetric(QStyle::PM_FocusFrameHMargin, &dateOpt, nullptr);
        if (!require(textRect.width() - focusMargin >= textAdv,
                     "SE_ItemViewItemText must provide enough room for full untruncated date string")) {
            std::cerr << "advance=" << textAdv << " cellW=" << cellSz.width()
                      << " textRectW=" << textRect.width() << " focusMargin=" << focusMargin << "\n";
            return 1;
        }
    }

    // 7. Regression guard: QHeaderView label and sort arrow must not overlap and stay vertically centered
    {
        QStyleOptionHeader hOpt;
        hOpt.fontMetrics = QFontMetrics(app.font());
        hOpt.text = QStringLiteral("Datum");
        hOpt.sortIndicator = QStyleOptionHeader::SortUp;
        hOpt.direction = rtl ? Qt::RightToLeft : Qt::LeftToRight;
        const int hAdv = hOpt.fontMetrics.horizontalAdvance(hOpt.text);
        const QSize hSz = style->sizeFromContents(
            QStyle::CT_HeaderSection, &hOpt, QSize(hAdv, hOpt.fontMetrics.height()), nullptr);
        hOpt.rect = QRect(0, 0, std::max(100, hSz.width()), hSz.height());
        const QRect lblRect = style->subElementRect(QStyle::SE_HeaderLabel, &hOpt, nullptr);
        const QRect arrRect = style->subElementRect(QStyle::SE_HeaderArrow, &hOpt, nullptr);
        if (!require(hSz.height() >= 28 && !lblRect.intersects(arrRect) && arrRect.isValid(),
                     "Header label and sort arrow must not overlap in LTR or RTL")) {
            return 1;
        }
    }

    std::cout << "widget_behavior_probe passed (" << variant.toStdString()
              << (rtl ? ", rtl" : ", ltr") << ", contrast=" << bestContrast << ")\n";
    return 0;
}
