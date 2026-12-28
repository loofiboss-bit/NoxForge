cmake_minimum_required(VERSION 3.24)

file(STRINGS "${CMAKE_CURRENT_SOURCE_DIR}/VERSION" NOXFORGE_PUBLIC_VERSION LIMIT_COUNT 1)
if(NOT NOXFORGE_PUBLIC_VERSION MATCHES "^[0-9]+\\.[0-9]+\\.[0-9]+(-[0-9A-Za-z.-]+)?$")
    message(FATAL_ERROR "VERSION must be SemVer: ${NOXFORGE_PUBLIC_VERSION}")
endif()
string(REGEX REPLACE "-.*$" "" NOXFORGE_CMAKE_VERSION "${NOXFORGE_PUBLIC_VERSION}")
project(NoxForge VERSION "${NOXFORGE_CMAKE_VERSION}" LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
    # Keep ELF contents and build IDs independent of rpmbuild's absolute topdir,
    # and enforce clean warning hygiene across all native targets.
    add_compile_options(
        "-Wall"
        "-Wextra"
        "-ffile-prefix-map=${CMAKE_SOURCE_DIR}=NoxForge-${NOXFORGE_PUBLIC_VERSION}"
        "-ffile-prefix-map=${CMAKE_BINARY_DIR}=NoxForge-${NOXFORGE_PUBLIC_VERSION}/build"
        "-frandom-seed=NoxForge-${NOXFORGE_PUBLIC_VERSION}"
    )
endif()

find_package(Qt6 6.7 REQUIRED COMPONENTS Core Gui Qml Quick Test Widgets)

option(NOXFORGE_ENABLE_SANITIZERS "Enable address and undefined behavior sanitizers" OFF)
option(NOXFORGE_BUILD_LIVE_INPUT "Build the bounded libei live-qualification helper" OFF)
set(NOXFORGE_BUILD_KDECORATION "AUTO" CACHE STRING "Build native KDecoration3 plugin (AUTO, ON, OFF)")
set_property(CACHE NOXFORGE_BUILD_KDECORATION PROPERTY STRINGS AUTO ON OFF)

if(NOXFORGE_BUILD_LIVE_INPUT)
    find_package(Qt6 6.7 REQUIRED COMPONENTS DBus)
    find_package(PkgConfig REQUIRED)
    pkg_check_modules(LIBEI REQUIRED IMPORTED_TARGET libei-1.0)
    add_executable(noxforge_live_input tools/noxforge-live-input.cpp)
    target_link_libraries(noxforge_live_input PRIVATE Qt6::Core Qt6::DBus PkgConfig::LIBEI)
    set_target_properties(noxforge_live_input PROPERTIES OUTPUT_NAME "noxforge-live-input")

    add_executable(noxforge_live_probe tools/noxforge-live-probe.cpp)
    target_link_libraries(noxforge_live_probe PRIVATE Qt6::Core Qt6::Gui Qt6::Widgets)
    set_target_properties(noxforge_live_probe PROPERTIES OUTPUT_NAME "noxforge-live-probe")
endif()

set(NOXFORGE_STYLE_SOURCES
    src/style/noxforgepalette.h
    src/style/noxforgemotion.h
    src/style/noxforgemotion.cpp
    src/style/noxforgestyle.h
    src/style/noxforgestyle.cpp
    src/style/noxforgestyleplugin.cpp
    src/style/noxforgestyleplugin.json
)

set(NOXFORGE_STYLE_BUILD_ID_INPUT
    "NoxForgeStyle-${NOXFORGE_PUBLIC_VERSION}|${CMAKE_CXX_COMPILER_ID}-${CMAKE_CXX_COMPILER_VERSION}|Qt-${Qt6_VERSION}|${CMAKE_CXX_FLAGS}|${CMAKE_CXX_FLAGS_RELEASE}|${CMAKE_SHARED_LINKER_FLAGS}"
)
foreach(source IN LISTS NOXFORGE_STYLE_SOURCES)
    file(SHA256 "${CMAKE_CURRENT_SOURCE_DIR}/${source}" source_sha256)
    string(APPEND NOXFORGE_STYLE_BUILD_ID_INPUT "|${source}:${source_sha256}")
endforeach()
string(SHA1 NOXFORGE_STYLE_BUILD_ID "${NOXFORGE_STYLE_BUILD_ID_INPUT}")

add_library(noxforge_style MODULE
    ${NOXFORGE_STYLE_SOURCES}
)
target_link_libraries(noxforge_style PRIVATE Qt6::Core Qt6::Gui Qt6::Widgets)
target_compile_definitions(noxforge_style PRIVATE QT_NO_KEYWORDS)
if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
    # LTO build IDs otherwise inherit rpmbuild's temporary absolute paths.
    target_link_options(noxforge_style PRIVATE "-Wl,--build-id=0x${NOXFORGE_STYLE_BUILD_ID}")
endif()
set_target_properties(noxforge_style PROPERTIES
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/plugins/styles"
    OUTPUT_NAME "noxforge6"
)

set(NOXFORGE_KDECORATION_BUILT OFF)
if(NOT NOXFORGE_BUILD_KDECORATION STREQUAL "OFF")
    find_package(KDecoration3 QUIET)
    find_package(KF6CoreAddons QUIET)
    if(NOXFORGE_BUILD_KDECORATION STREQUAL "ON" AND (NOT KDecoration3_FOUND OR NOT KF6CoreAddons_FOUND))
        message(FATAL_ERROR "NOXFORGE_BUILD_KDECORATION=ON requires KDecoration3 and KF6::CoreAddons")
    endif()
    if(KDecoration3_FOUND AND KF6CoreAddons_FOUND)
        set(NOXFORGE_KDECORATION_BUILT ON)
        set(NOXFORGE_DECORATION_SOURCES
            src/style/noxforgepalette.h
            src/decoration/noxforgedecorationconfig.h
            src/decoration/noxforgedecorationconfig.cpp
            src/decoration/noxforgedecorationbutton.h
            src/decoration/noxforgedecorationbutton.cpp
            src/decoration/noxforgedecoration.h
            src/decoration/noxforgedecoration.cpp
            src/decoration/noxforgedecorationplugin.cpp
            src/decoration/noxforgedecoration.json
        )
        set(NOXFORGE_DECORATION_BUILD_ID_INPUT
            "NoxForgeDecoration-${NOXFORGE_PUBLIC_VERSION}|${CMAKE_CXX_COMPILER_ID}-${CMAKE_CXX_COMPILER_VERSION}|Qt-${Qt6_VERSION}|${CMAKE_CXX_FLAGS}|${CMAKE_CXX_FLAGS_RELEASE}|${CMAKE_SHARED_LINKER_FLAGS}"
        )
        foreach(source IN LISTS NOXFORGE_DECORATION_SOURCES)
            file(SHA256 "${CMAKE_CURRENT_SOURCE_DIR}/${source}" source_sha256)
            string(APPEND NOXFORGE_DECORATION_BUILD_ID_INPUT "|${source}:${source_sha256}")
        endforeach()
        string(SHA1 NOXFORGE_DECORATION_BUILD_ID "${NOXFORGE_DECORATION_BUILD_ID_INPUT}")

        add_library(noxforge_decoration MODULE ${NOXFORGE_DECORATION_SOURCES})
        target_include_directories(noxforge_decoration PRIVATE src/style src/decoration)
        target_link_libraries(noxforge_decoration PRIVATE
            Qt6::Core
            Qt6::Gui
            KDecoration3::KDecoration
            KF6::CoreAddons
        )
        target_compile_definitions(noxforge_decoration PRIVATE QT_NO_KEYWORDS)
        if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
            target_link_options(noxforge_decoration PRIVATE "-Wl,--build-id=0x${NOXFORGE_DECORATION_BUILD_ID}")
        endif()
        set_target_properties(noxforge_decoration PROPERTIES
            LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/plugins/org.kde.kdecoration3"
            PREFIX ""
            OUTPUT_NAME "io.github.loofiboss.noxforge"
        )

        add_executable(noxforge_kdecoration3_probe
            tests/qt/kdecoration3_probe.cpp
            src/style/noxforgepalette.h
            src/decoration/noxforgedecorationconfig.h
            src/decoration/noxforgedecorationconfig.cpp
            src/decoration/noxforgedecorationbutton.h
            src/decoration/noxforgedecorationbutton.cpp
            src/decoration/noxforgedecoration.h
            src/decoration/noxforgedecoration.cpp
        )
        target_include_directories(noxforge_kdecoration3_probe PRIVATE src/style src/decoration)
        target_link_libraries(noxforge_kdecoration3_probe PRIVATE
            Qt6::Core
            Qt6::Gui
            KDecoration3::KDecoration
            KDecoration3::KDecoration3Private
        )
        target_compile_definitions(noxforge_kdecoration3_probe PRIVATE QT_NO_KEYWORDS)
    endif()
endif()

set(NOXFORGE_APPLET_SOURCES
    src/style/noxforgepalette.h
    src/applet/noxforgeappletbackend.h
    src/applet/noxforgeappletbackend.cpp
    src/applet/noxforgeappletplugin.cpp
)
set(NOXFORGE_APPLET_BUILD_ID_INPUT
    "NoxForgeApplet-${NOXFORGE_PUBLIC_VERSION}|${CMAKE_CXX_COMPILER_ID}-${CMAKE_CXX_COMPILER_VERSION}|Qt-${Qt6_VERSION}|${CMAKE_CXX_FLAGS}|${CMAKE_CXX_FLAGS_RELEASE}|${CMAKE_SHARED_LINKER_FLAGS}"
)
foreach(source IN LISTS NOXFORGE_APPLET_SOURCES)
    file(SHA256 "${CMAKE_CURRENT_SOURCE_DIR}/${source}" source_sha256)
    string(APPEND NOXFORGE_APPLET_BUILD_ID_INPUT "|${source}:${source_sha256}")
endforeach()
string(SHA1 NOXFORGE_APPLET_BUILD_ID "${NOXFORGE_APPLET_BUILD_ID_INPUT}")

add_library(noxforge_applet_plugin MODULE ${NOXFORGE_APPLET_SOURCES})
target_include_directories(noxforge_applet_plugin PRIVATE src/style src/applet)
target_link_libraries(noxforge_applet_plugin PRIVATE Qt6::Core Qt6::Gui Qt6::Qml)
target_compile_definitions(noxforge_applet_plugin PRIVATE QT_NO_KEYWORDS)
if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
    target_link_options(noxforge_applet_plugin PRIVATE "-Wl,--build-id=0x${NOXFORGE_APPLET_BUILD_ID}")
endif()
set_target_properties(noxforge_applet_plugin PROPERTIES
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/qml/io/github/loofiboss/noxforge/applet"
    OUTPUT_NAME "noxforgeappletplugin"
)
configure_file(
    "${CMAKE_CURRENT_SOURCE_DIR}/src/applet/qmldir"
    "${CMAKE_BINARY_DIR}/qml/io/github/loofiboss/noxforge/applet/qmldir"
    COPYONLY
)

add_executable(noxforge_applet_backend_probe
    tests/qt/applet_backend_probe.cpp
    src/style/noxforgepalette.h
    src/applet/noxforgeappletbackend.h
    src/applet/noxforgeappletbackend.cpp
)
target_include_directories(noxforge_applet_backend_probe PRIVATE src/style src/applet)
target_link_libraries(noxforge_applet_backend_probe PRIVATE Qt6::Core Qt6::Gui Qt6::Qml Qt6::Test)
target_compile_definitions(noxforge_applet_backend_probe PRIVATE QT_NO_KEYWORDS)

add_executable(noxforge_style_probe tests/qt/style_probe.cpp)
target_link_libraries(noxforge_style_probe PRIVATE Qt6::Core Qt6::Widgets)

add_executable(noxforge_menu_probe tests/qt/menu_probe.cpp)
target_link_libraries(noxforge_menu_probe PRIVATE Qt6::Test Qt6::Widgets)

add_executable(noxforge_widget_behavior_probe tests/qt/widget_behavior_probe.cpp)
target_link_libraries(noxforge_widget_behavior_probe PRIVATE Qt6::Core Qt6::Gui Qt6::Widgets)

add_executable(
    noxforge_motion_probe
    tests/qt/motion_probe.cpp
    src/style/noxforgepalette.h
    src/style/noxforgemotion.h
    src/style/noxforgemotion.cpp
)
target_include_directories(noxforge_motion_probe PRIVATE src/style)
target_link_libraries(noxforge_motion_probe PRIVATE Qt6::Core Qt6::Widgets)

add_executable(
    noxforge_motion_qualification_probe
    tests/qt/motion_qualification_probe.cpp
    src/style/noxforgepalette.h
    src/style/noxforgemotion.h
    src/style/noxforgemotion.cpp
)
target_include_directories(noxforge_motion_qualification_probe PRIVATE src/style)
target_link_libraries(noxforge_motion_qualification_probe PRIVATE Qt6::Core Qt6::Widgets)

add_executable(noxforge_accessibility_probe tests/qt/accessibility_probe.cpp)
target_link_libraries(noxforge_accessibility_probe PRIVATE Qt6::Core Qt6::Gui Qt6::Widgets)

add_executable(noxforge_icon_resolution_probe tests/qt/icon_resolution_probe.cpp)
target_link_libraries(noxforge_icon_resolution_probe PRIVATE Qt6::Core Qt6::Gui)

add_executable(noxforge_widget_gallery tools/widget_gallery.cpp)
target_link_libraries(noxforge_widget_gallery PRIVATE Qt6::Core Qt6::Gui Qt6::Widgets)

add_executable(noxforge_motion_state_renderer tools/motion_state_renderer.cpp)
target_link_libraries(noxforge_motion_state_renderer PRIVATE Qt6::Core Qt6::Gui Qt6::Widgets)

add_executable(noxforge_sddm_renderer tools/sddm_renderer.cpp)
target_link_libraries(noxforge_sddm_renderer PRIVATE Qt6::Core Qt6::Gui Qt6::Qml Qt6::Quick)

add_executable(noxforge_session_renderer tools/session_renderer.cpp)
target_link_libraries(noxforge_session_renderer PRIVATE Qt6::Core Qt6::Gui Qt6::Qml Qt6::Quick)

add_executable(
    noxforge_north_star_renderer
    tools/north_star_renderer.cpp
    src/style/noxforgepalette.h
)
target_include_directories(noxforge_north_star_renderer PRIVATE src/style)
target_link_libraries(noxforge_north_star_renderer PRIVATE Qt6::Core Qt6::Gui)

if(NOXFORGE_ENABLE_SANITIZERS)
    foreach(
        target
        noxforge_style
        noxforge_style_probe
        noxforge_menu_probe
        noxforge_motion_probe
        noxforge_motion_qualification_probe
        noxforge_accessibility_probe
        noxforge_widget_behavior_probe
        noxforge_icon_resolution_probe
        noxforge_applet_plugin
        noxforge_applet_backend_probe
        noxforge_widget_gallery
        noxforge_motion_state_renderer
        noxforge_sddm_renderer
        noxforge_session_renderer
        noxforge_north_star_renderer
    )
        target_compile_options(${target} PRIVATE -fsanitize=address,undefined -fno-omit-frame-pointer)
        target_link_options(${target} PRIVATE -fsanitize=address,undefined)
    endforeach()
    if(NOXFORGE_KDECORATION_BUILT)
        foreach(target noxforge_decoration noxforge_kdecoration3_probe)
            target_compile_options(${target} PRIVATE -fsanitize=address,undefined -fno-omit-frame-pointer)
            target_link_options(${target} PRIVATE -fsanitize=address,undefined)
        endforeach()
    endif()
endif()

enable_testing()
add_test(NAME style-plugin-discovery COMMAND noxforge_style_probe)
set_tests_properties(style-plugin-discovery PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_PLUGIN_PATH=${CMAKE_BINARY_DIR}/plugins")

add_test(
    NAME applet-backend-probe
    COMMAND noxforge_applet_backend_probe "$<TARGET_FILE:noxforge_applet_plugin>"
)
set_tests_properties(applet-backend-probe PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")

if(NOXFORGE_KDECORATION_BUILT)
    add_test(
        NAME kdecoration3-plugin-and-config
        COMMAND noxforge_kdecoration3_probe "$<TARGET_FILE:noxforge_decoration>"
    )
    set_tests_properties(kdecoration3-plugin-and-config PROPERTIES
        ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_PLUGIN_PATH=${CMAKE_BINARY_DIR}/plugins")
endif()

function(add_noxforge_menu_test name scale variant)
    add_test(NAME ${name} COMMAND noxforge_menu_probe ${ARGN})
    set_tests_properties(${name} PROPERTIES
        ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_PLUGIN_PATH=${CMAKE_BINARY_DIR}/plugins;QT_SCALE_FACTOR=${scale};NOXFORGE_VARIANT=${variant}")
endfunction()

foreach(variant graphite obsidian)
    add_noxforge_menu_test(menu-${variant}-100 1.0 ${variant})
    add_noxforge_menu_test(menu-${variant}-125 1.25 ${variant})
    add_noxforge_menu_test(menu-${variant}-150 1.5 ${variant})
    add_noxforge_menu_test(menu-${variant}-200 2.0 ${variant})
    add_noxforge_menu_test(menu-${variant}-rtl-150 1.5 ${variant} --rtl)

    add_test(NAME widget-behavior-${variant}-100 COMMAND noxforge_widget_behavior_probe)
    set_tests_properties(widget-behavior-${variant}-100 PROPERTIES
        ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_PLUGIN_PATH=${CMAKE_BINARY_DIR}/plugins;QT_SCALE_FACTOR=1.0;NOXFORGE_VARIANT=${variant}")
    add_test(NAME widget-behavior-${variant}-150-rtl COMMAND noxforge_widget_behavior_probe --rtl)
    set_tests_properties(widget-behavior-${variant}-150-rtl PROPERTIES
        ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_PLUGIN_PATH=${CMAKE_BINARY_DIR}/plugins;QT_SCALE_FACTOR=1.5;NOXFORGE_VARIANT=${variant}")
endforeach()

function(add_noxforge_gallery_test name scale rtl page)
    if(rtl)
        add_test(NAME ${name} COMMAND noxforge_widget_gallery --rtl --page=${page})
    else()
        add_test(NAME ${name} COMMAND noxforge_widget_gallery --page=${page})
    endif()
    set_tests_properties(${name} PROPERTIES
        ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_PLUGIN_PATH=${CMAKE_BINARY_DIR}/plugins;QT_SCALE_FACTOR=${scale}")
endfunction()

add_noxforge_gallery_test(widget-gallery-ltr-100 1.0 FALSE controls)
add_noxforge_gallery_test(widget-gallery-ltr-125 1.25 FALSE controls)
add_noxforge_gallery_test(widget-gallery-ltr-140 1.4 FALSE controls)
add_noxforge_gallery_test(widget-gallery-ltr-150 1.5 FALSE controls)
add_noxforge_gallery_test(widget-gallery-ltr-175 1.75 FALSE controls)
add_noxforge_gallery_test(widget-gallery-ltr-200 2.0 FALSE controls)
add_noxforge_gallery_test(widget-gallery-rtl-100 1.0 TRUE controls)
add_noxforge_gallery_test(widget-gallery-rtl-125 1.25 TRUE controls)
add_noxforge_gallery_test(widget-gallery-rtl-140 1.4 TRUE controls)
add_noxforge_gallery_test(widget-gallery-rtl-150 1.5 TRUE controls)
add_noxforge_gallery_test(widget-gallery-rtl-175 1.75 TRUE controls)
add_noxforge_gallery_test(widget-gallery-rtl-200 2.0 TRUE controls)
add_noxforge_gallery_test(widget-gallery-data-page 1.0 FALSE data)
add_noxforge_gallery_test(widget-gallery-menu-page 1.0 FALSE menu)
add_noxforge_gallery_test(widget-gallery-states-page 1.0 FALSE states)
add_noxforge_gallery_test(widget-gallery-stress-page 1.0 FALSE stress)
add_test(
    NAME sddm-qml-surface
    COMMAND noxforge_sddm_renderer
        "${CMAKE_SOURCE_DIR}/sddm/NoxForge/Main.qml"
        "${CMAKE_SOURCE_DIR}/sddm/NoxForge/background.png"
        "${CMAKE_BINARY_DIR}/sddm-qml-surface.png"
)
add_test(
    NAME sddm-obsidian-qml-surface
    COMMAND noxforge_sddm_renderer
        "${CMAKE_SOURCE_DIR}/sddm/NoxForgeObsidian/Main.qml"
        "${CMAKE_SOURCE_DIR}/sddm/NoxForgeObsidian/background.png"
        "${CMAKE_BINARY_DIR}/sddm-obsidian-qml-surface.png"
)
add_test(NAME motion-controller-lifecycle COMMAND noxforge_motion_probe)
set_tests_properties(motion-controller-lifecycle PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen"
    RUN_SERIAL TRUE
)
add_test(NAME motion-qualification-500-cycles COMMAND noxforge_motion_qualification_probe)
set_tests_properties(motion-qualification-500-cycles PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen"
)
add_test(NAME accessibility-platform-preference COMMAND noxforge_accessibility_probe)
set_tests_properties(accessibility-platform-preference PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_PLUGIN_PATH=${CMAKE_BINARY_DIR}/plugins;QT_STYLE_OVERRIDE=NoxForge"
)
add_test(
    NAME icon-theme-resolution
    COMMAND noxforge_icon_resolution_probe "${CMAKE_SOURCE_DIR}"
)
set_tests_properties(icon-theme-resolution PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen"
)
set_tests_properties(sddm-qml-surface sddm-obsidian-qml-surface PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")

function(add_noxforge_session_test name surface qml scenario)
    set(scale 1.0)
    if(ARGC GREATER 4)
        set(scale ${ARGV4})
    endif()
    set(view_width 1280)
    set(view_height 720)
    if(ARGC GREATER 6)
        set(view_width ${ARGV5})
        set(view_height ${ARGV6})
    endif()
    add_test(
        NAME ${name}
        COMMAND noxforge_session_renderer
            ${surface}
            "${CMAKE_SOURCE_DIR}/${qml}"
            "${CMAKE_SOURCE_DIR}/sddm/NoxForge/background.png"
            "${CMAKE_BINARY_DIR}/${name}.png"
            ${view_width}
            ${view_height}
            ${scenario}
            "${CMAKE_SOURCE_DIR}"
    )
    set_tests_properties(${name} PROPERTIES
        ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_SCALE_FACTOR=${scale}"
    )
endfunction()

add_noxforge_session_test(session-sddm-surface sddm sddm/NoxForge/Main.qml long-rtl)
add_noxforge_session_test(
    session-lockscreen-surface
    lockscreen
    look-and-feel/io.github.loofiboss.noxforge.desktop/contents/lockscreen/LockScreen.qml
    standard
)
add_noxforge_session_test(
    session-lockscreen-obsidian-surface
    lockscreen
    look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop/contents/lockscreen/LockScreen.qml
    standard
)
add_noxforge_session_test(
    session-splash-surface
    splash
    look-and-feel/io.github.loofiboss.noxforge.desktop/contents/splash/Splash.qml
    empty-reduced
)
add_noxforge_session_test(
    session-logout-surface
    logout
    look-and-feel/io.github.loofiboss.noxforge.desktop/contents/logout/Logout.qml
    keyboard
)
add_noxforge_session_test(
    session-tabbox-surface
    tabbox
    kwin/tabbox/io.github.loofiboss.noxforge.desktop/contents/ui/Switcher.qml
    long-rtl
)

foreach(scale IN ITEMS 1.0 1.25 1.4 1.5 1.75 2.0)
    string(REPLACE "." "" scale_id "${scale}")
    add_noxforge_session_test(
        session-disabled-controls-${scale_id}
        sddm sddm/NoxForge/Main.qml disabled-controls ${scale}
    )
    add_noxforge_session_test(
        session-focus-horizontal-${scale_id}
        tabbox kwin/tabbox/io.github.loofiboss.noxforge.desktop/contents/ui/Switcher.qml
        focus-layout ${scale}
    )
    add_noxforge_session_test(
        session-focus-vertical-${scale_id}
        tabbox kwin/tabbox/io.github.loofiboss.noxforge.desktop/contents/ui/Switcher.qml
        focus-layout ${scale} 800 1200
    )
    add_noxforge_session_test(
        session-sddm-scale-${scale_id}
        sddm
        sddm/NoxForge/Main.qml
        standard
        ${scale}
    )
    add_noxforge_session_test(
        session-splash-scale-${scale_id}
        splash
        look-and-feel/io.github.loofiboss.noxforge.desktop/contents/splash/Splash.qml
        standard
        ${scale}
    )
    add_noxforge_session_test(
        session-logout-scale-${scale_id}
        logout
        look-and-feel/io.github.loofiboss.noxforge.desktop/contents/logout/Logout.qml
        standard
        ${scale}
    )
    add_noxforge_session_test(
        session-tabbox-scale-${scale_id}
        tabbox
        kwin/tabbox/io.github.loofiboss.noxforge.desktop/contents/ui/Switcher.qml
        standard
        ${scale}
    )
endforeach()

add_noxforge_session_test(
    session-tabbox-empty
    tabbox
    kwin/tabbox/io.github.loofiboss.noxforge.desktop/contents/ui/Switcher.qml
    empty
)
add_noxforge_session_test(
    session-tabbox-many
    tabbox
    kwin/tabbox/io.github.loofiboss.noxforge.desktop/contents/ui/Switcher.qml
    many
)
add_noxforge_session_test(
    session-tabbox-keyboard
    tabbox
    kwin/tabbox/io.github.loofiboss.noxforge.desktop/contents/ui/Switcher.qml
    keyboard
)
add_noxforge_session_test(
    session-tabbox-missing-icon
    tabbox
    kwin/tabbox/io.github.loofiboss.noxforge.desktop/contents/ui/Switcher.qml
    missing-icon
)

include(GNUInstallDirs)
install(TARGETS noxforge_style
    LIBRARY DESTINATION "${QT6_INSTALL_PLUGINS}/styles"
)
if(NOXFORGE_KDECORATION_BUILT)
    install(TARGETS noxforge_decoration
        LIBRARY DESTINATION "${QT6_INSTALL_PLUGINS}/org.kde.kdecoration3"
    )
endif()

set(NOXFORGE_THEME_ID "io.github.loofiboss.noxforge.desktop")
set(NOXFORGE_OBSIDIAN_THEME_ID "io.github.loofiboss.noxforge.obsidian.desktop")

install(
    FILES
        color-schemes/NoxForgeDark.colors
        color-schemes/NoxForgeObsidian.colors
    DESTINATION "${CMAKE_INSTALL_DATADIR}/color-schemes"
)
install(
    FILES
        konsole/NoxForge.colorscheme
        konsole/NoxForgeObsidian.colorscheme
    DESTINATION "${CMAKE_INSTALL_DATADIR}/konsole"
)
install(
    DIRECTORY themes/NoxForge/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/themes/NoxForge"
)
install(
    DIRECTORY themes/NoxForgeObsidian/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/themes/NoxForgeObsidian"
)
install(
    FILES
        syntax/kate/NoxForge.theme
        syntax/kate/NoxForgeObsidian.theme
    DESTINATION "${CMAKE_INSTALL_DATADIR}/org.kde.syntax-highlighting/themes"
)
install(
    DIRECTORY terminals/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/noxforge/terminals"
)
install(
    DIRECTORY editors/vscode/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/noxforge/editors/vscode"
)
install(
    DIRECTORY editors/neovim/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/noxforge/editors/neovim"
)
install(
    DIRECTORY editors/helix/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/noxforge/editors/helix"
)
install(
    DIRECTORY editors/zed/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/noxforge/editors/zed"
)
install(
    DIRECTORY browsers/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/noxforge/browsers"
)
install(
    DIRECTORY apps/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/noxforge/apps"
)
install(
    DIRECTORY tools/fastfetch/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/noxforge/fastfetch"
)
install(
    DIRECTORY union/styles/noxforge/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/union/styles/noxforge"
)
install(
    DIRECTORY union/styles/noxforge-rtl/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/union/styles/noxforge-rtl"
)
install(
    DIRECTORY union/styles/noxforge-obsidian/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/union/styles/noxforge-obsidian"
)
install(
    DIRECTORY union/styles/noxforge-obsidian-rtl/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/union/styles/noxforge-obsidian-rtl"
)
install(TARGETS noxforge_applet_plugin
    LIBRARY DESTINATION "${QT6_INSTALL_QML}/io/github/loofiboss/noxforge/applet"
)
install(
    FILES src/applet/qmldir
    DESTINATION "${QT6_INSTALL_QML}/io/github/loofiboss/noxforge/applet"
)
install(
    DIRECTORY plasma/plasmoids/io.github.loofiboss.noxforge.applet/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/plasma/plasmoids/io.github.loofiboss.noxforge.applet"
)
install(
    DIRECTORY "plasma/desktoptheme/${NOXFORGE_THEME_ID}/"
    DESTINATION "${CMAKE_INSTALL_DATADIR}/plasma/desktoptheme/${NOXFORGE_THEME_ID}"
)
install(
    DIRECTORY "plasma/desktoptheme/${NOXFORGE_OBSIDIAN_THEME_ID}/"
    DESTINATION "${CMAKE_INSTALL_DATADIR}/plasma/desktoptheme/${NOXFORGE_OBSIDIAN_THEME_ID}"
)
install(
    DIRECTORY "aurorae/${NOXFORGE_THEME_ID}/"
    DESTINATION "${CMAKE_INSTALL_DATADIR}/aurorae/themes/${NOXFORGE_THEME_ID}"
)
install(
    DIRECTORY "aurorae/${NOXFORGE_OBSIDIAN_THEME_ID}/"
    DESTINATION "${CMAKE_INSTALL_DATADIR}/aurorae/themes/${NOXFORGE_OBSIDIAN_THEME_ID}"
)
install(
    DIRECTORY icons/NoxForge/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/icons/NoxForge"
)
install(
    DIRECTORY cursors/NoxForge-Cursors/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/icons/NoxForge-Cursors"
)
install(
    DIRECTORY sounds/NoxForge/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/sounds/NoxForge"
)
install(
    DIRECTORY "look-and-feel/${NOXFORGE_THEME_ID}/"
    DESTINATION "${CMAKE_INSTALL_DATADIR}/plasma/look-and-feel/${NOXFORGE_THEME_ID}"
)
install(
    DIRECTORY "look-and-feel/${NOXFORGE_OBSIDIAN_THEME_ID}/"
    DESTINATION "${CMAKE_INSTALL_DATADIR}/plasma/look-and-feel/${NOXFORGE_OBSIDIAN_THEME_ID}"
)
install(
    DIRECTORY "kwin/tabbox/${NOXFORGE_THEME_ID}/"
    DESTINATION "${CMAKE_INSTALL_DATADIR}/kwin/tabbox/${NOXFORGE_THEME_ID}"
)
install(
    DIRECTORY "kwin/tabbox/${NOXFORGE_OBSIDIAN_THEME_ID}/"
    DESTINATION "${CMAKE_INSTALL_DATADIR}/kwin/tabbox/${NOXFORGE_OBSIDIAN_THEME_ID}"
)
install(
    DIRECTORY wallpapers/NoxForge/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/wallpapers/NoxForge"
)
install(
    DIRECTORY wallpapers/NoxForge-Quiet/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/wallpapers/NoxForge-Quiet"
)
install(
    DIRECTORY wallpapers/NoxForge-Ultrawide/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/wallpapers/NoxForge-Ultrawide"
)
install(
    DIRECTORY wallpapers/NoxForge-Obsidian/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/wallpapers/NoxForge-Obsidian"
)
install(
    DIRECTORY wallpapers/NoxForge-Obsidian-Ultrawide/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/wallpapers/NoxForge-Obsidian-Ultrawide"
)
install(
    DIRECTORY sddm/NoxForge/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/sddm/themes/NoxForge"
)
install(
    DIRECTORY sddm/NoxForgeObsidian/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/sddm/themes/NoxForgeObsidian"
)
install(
    PROGRAMS
        tools/noxforge-doctor
        tools/noxforge-opacity
        tools/noxforge-ctl
    DESTINATION "${CMAKE_INSTALL_BINDIR}"
)
install(
    PROGRAMS
        tools/opacity_gui.py
        tools/control_center.py
    DESTINATION "${CMAKE_INSTALL_DATADIR}/noxforge"
)
install(
    FILES
        tools/noxforge_core.py
    DESTINATION "${CMAKE_INSTALL_DATADIR}/noxforge"
)
install(
    DIRECTORY tools/noxforge_lib/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/noxforge/noxforge_lib"
    PATTERN "__pycache__" EXCLUDE
    PATTERN "*.pyc" EXCLUDE
)
install(
    FILES
        distribution/io.github.loofiboss.noxforge.opacity.desktop
        distribution/io.github.loofiboss.noxforge.controlcenter.desktop
    DESTINATION "${CMAKE_INSTALL_DATADIR}/applications"
)
install(
    FILES
        icons/hicolor/scalable/apps/io.github.loofiboss.noxforge.opacity.svg
        icons/hicolor/scalable/apps/noxforge-opacity.svg
        icons/hicolor/scalable/apps/io.github.loofiboss.noxforge.controlcenter.svg
        icons/hicolor/scalable/apps/noxforge-controlcenter.svg
    DESTINATION "${CMAKE_INSTALL_DATADIR}/icons/hicolor/scalable/apps"
)
install(
    FILES VERSION
    DESTINATION "${CMAKE_INSTALL_DATADIR}/noxforge"
)
install(
    FILES distribution/release-manifest.json
    DESTINATION "${CMAKE_INSTALL_DATADIR}/noxforge"
)
install(
    FILES
        docs/man/noxforge-doctor.1
        docs/man/noxforge-opacity.1
        docs/man/noxforge-ctl.1
    DESTINATION "${CMAKE_INSTALL_MANDIR}/man1"
)
