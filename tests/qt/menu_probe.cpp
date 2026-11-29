// SPDX-License-Identifier: MIT
#include <QApplication>
#include <QImage>
#include <QMenu>
#include <QStyleFactory>
#include <QTemporaryDir>
#include <QTest>
#include <cmath>

namespace {

double luminance(const QColor &color)
{
    const auto linear = [](double channel) {
        return channel <= 0.04045 ? channel / 12.92
                                  : std::pow((channel + 0.055) / 1.055, 2.4);
    };
    return 0.2126 * linear(color.redF()) + 0.7152 * linear(color.greenF())
        + 0.0722 * linear(color.blueF());
}

// Sample the brightest painted text pixel against the row fill, excluding the
// leading selection marker and the shortcut column.
double labelContrast(const QImage &image, QRect row, Qt::LayoutDirection direction)
{
    const auto scale = image.devicePixelRatio();
    const auto pixel = [scale](int logical) { return qRound(logical * scale); };
    const QColor fill = image.pixelColor(pixel(row.center().x()), pixel(row.top() + 4));
    const QRect label = direction == Qt::RightToLeft
        ? row.adjusted(row.width() / 3, 5, -34, -5)
        : row.adjusted(34, 5, -row.width() / 3, -5);
    double brightest = 0;
    for (int y = pixel(label.top()); y <= pixel(label.bottom()); ++y) {
        for (int x = pixel(label.left()); x <= pixel(label.right()); ++x) {
            brightest = qMax(brightest, luminance(image.pixelColor(x, y)));
        }
    }
    return (brightest + 0.05) / (luminance(fill) + 0.05);
}

} // namespace

int main(int argc, char **argv)
{
    QTemporaryDir config;
    if (!config.isValid()) return 1;
    qputenv("XDG_CONFIG_HOME", config.path().toUtf8());
    QApplication app(argc, argv);
    auto *style = QStyleFactory::create(QStringLiteral("NoxForge"));
    if (!style) return 2;
    app.setStyle(style);

    const bool rtl = app.arguments().contains(QStringLiteral("--rtl"));
    const auto direction = rtl ? Qt::RightToLeft : Qt::LeftToRight;
    QMenu menu;
    menu.setLayoutDirection(direction);
    QPixmap icon(16, 16);
    icon.fill(Qt::cyan);
    auto *open = menu.addAction(QIcon(icon), QStringLiteral("Öppna i &nytt fönster"));
    open->setShortcut(QKeySequence(QStringLiteral("Ctrl+Alt+Shift+N")));
    auto *disabled = menu.addAction(QStringLiteral("Byt namn"));
    disabled->setEnabled(false);
    auto *submenu = menu.addMenu(QIcon(icon), QStringLiteral("Öppna &mapp med ett annat program"));
    auto *editor = submenu->addAction(QStringLiteral("Kate"));
    bool triggered = false;
    QObject::connect(editor, &QAction::triggered, [&triggered] { triggered = true; });

    const QPoint origin(10, 10);
    QCursor::setPos(origin);
    menu.popup(origin);
    QApplication::processEvents();
    if (!menu.hasMouseTracking()) {
        qWarning("A real QMenu did not enable mouse tracking");
        return 3;
    }
    const QRect openRow = menu.actionGeometry(open);
    const QRect disabledRow = menu.actionGeometry(disabled);
    const QRect submenuRow = menu.actionGeometry(submenu->menuAction());
    const auto metrics = menu.fontMetrics();
    const int requiredWidth = metrics.horizontalAdvance(QStringLiteral("Öppna i nytt fönster"))
        + metrics.horizontalAdvance(open->shortcut().toString(QKeySequence::NativeText)) + 68;
    if (openRow.width() < requiredWidth || !menu.rect().contains(submenuRow)
        || openRow.intersects(disabledRow) || disabledRow.intersects(submenuRow)) {
        qWarning("Menu rows have insufficient room for their text, icon, or shortcut");
        return 4;
    }

    const auto moveTo = [&menu](QRect row) {
        QTest::mouseMove(&menu, row.center());
        QTest::mouseMove(&menu, row.center() + QPoint(6, 0));
    };
    moveTo(openRow);
    if (!QTest::qWaitFor([&] { return menu.activeAction() == open; })) {
        qWarning("Pointer did not activate the enabled row");
        return 5;
    }
    const auto image = menu.grab().toImage();
    if (labelContrast(image, openRow, direction) < 4.5
        || labelContrast(image, disabledRow, direction) < 3.0) {
        qWarning("Rendered menu labels do not meet the contrast contract");
        return 6;
    }

    moveTo(disabledRow);
    if (menu.activeAction() == disabled) return 7;
    moveTo(submenuRow);
    if (!QTest::qWaitFor([&] { return submenu->isVisible(); })) {
        qWarning("Pointer did not open the submenu");
        return 8;
    }
    QTest::keyClick(submenu, Qt::Key_Escape);
    if (submenu->isVisible() || !menu.isVisible()) return 9;
    menu.setActiveAction(open);
    QTest::keyClick(&menu, Qt::Key_Down);
    if (menu.activeAction() != submenu->menuAction()) return 10;
    QTest::keyClick(&menu, rtl ? Qt::Key_Left : Qt::Key_Right);
    if (!QTest::qWaitFor([&] { return submenu->isVisible(); })) return 11;
    if (!submenu->activeAction()) QTest::keyClick(submenu, Qt::Key_Down);
    QTest::keyClick(submenu, Qt::Key_Return);
    if (!triggered || menu.isVisible()) return 12;
    return 0;
}
