"""Shell completion script generators (bash, zsh, fish) for noxforge-ctl."""

from __future__ import annotations

from .ecosystem import SUPPORTED_ECOSYSTEM_APPS
from .repair import SAFE_REPAIR_IDS


def generate_completion(shell: str) -> str:
    """Generate shell autocompletion script for bash, zsh, or fish."""
    subcommands = [
        "switch", "apply", "setup", "sync", "accent", "status", "flatpak",
        "motion", "wallpaper", "preset", "fastfetch", "export", "import", "opacity", "doctor",
        "schedule", "ecosystem", "gui", "union", "kwin-csd", "decoration", "applet", "repair", "icons", "completion",
    ]
    subcmds_str = " ".join(subcommands)
    accents_str = "lime cyan violet amber crimson ice system custom"
    profiles_str = "graphite obsidian"
    wallpapers_str = "standard obsidian quiet ultrawide obsidian-ultrawide"
    eco_apps_str = " ".join(SUPPORTED_ECOSYSTEM_APPS.keys())
    repair_ids_str = " ".join(SAFE_REPAIR_IDS)

    if shell == "bash":
        return f"""# bash completion for noxforge-ctl
_noxforge_ctl() {{
    local cur prev words cword
    _init_completion || return

    local commands="{subcmds_str}"
    local profiles="{profiles_str}"
    local accents="{accents_str}"
    local wallpapers="{wallpapers_str}"
    local eco_apps="{eco_apps_str}"

    if [[ $cword -eq 1 ]]; then
        COMPREPLY=($(compgen -W "$commands --help --version" -- "$cur"))
        return 0
    fi

    case "${{words[1]}}" in
        switch|apply|setup|sync)
            COMPREPLY=($(compgen -W "$profiles --no-reload --dry-run --json" -- "$cur"))
            ;;
        accent)
            COMPREPLY=($(compgen -W "$accents --from-wallpaper --sync-wallpaper --no-reload --dry-run --json" -- "$cur"))
            ;;
        preset)
            COMPREPLY=($(compgen -W "list save apply delete --no-reload --dry-run --json" -- "$cur"))
            ;;
        fastfetch)
            COMPREPLY=($(compgen -W "--preset main cyber minimal --status --dry-run --json" -- "$cur"))
            ;;
        wallpaper)
            COMPREPLY=($(compgen -W "$wallpapers --list --dry-run --json" -- "$cur"))
            ;;
        flatpak)
            COMPREPLY=($(compgen -W "--status --enable --disable --dry-run --json" -- "$cur"))
            ;;
        motion)
            COMPREPLY=($(compgen -W "--status --standard --reduced --dry-run --json" -- "$cur"))
            ;;
        union)
            COMPREPLY=($(compgen -W "--enable --disable --status --profile $profiles --dry-run --json" -- "$cur"))
            ;;
        kwin-csd)
            COMPREPLY=($(compgen -W "--enable --disable --status --profile $profiles --dry-run --json" -- "$cur"))
            ;;
        decoration)
            COMPREPLY=($(compgen -W "--mode status kdecoration aurorae --border-size none tiny normal large --opacity --shadow-strength --forge-notch --no-forge-notch --accent-rail --no-accent-rail --profile $profiles --dry-run --json" -- "$cur"))
            ;;
        applet)
            COMPREPLY=($(compgen -W "--status --json" -- "$cur"))
            ;;
        repair)
            COMPREPLY=($(compgen -W "--only {repair_ids_str} --list --rollback --dry-run --json" -- "$cur"))
            ;;
        icons)
            COMPREPLY=($(compgen -W "--status --sync-accent --verify --dry-run --json" -- "$cur"))
            ;;
        ecosystem)
            if [[ $cword -eq 2 ]]; then
                COMPREPLY=($(compgen -W "status apply restore rollback" -- "$cur"))
            else
                COMPREPLY=($(compgen -W "all $eco_apps --include-undetected --dry-run --json" -- "$cur"))
            fi
            ;;
        completion)
            COMPREPLY=($(compgen -W "bash zsh fish" -- "$cur"))
            ;;
        *)
            ;;
    esac
}}
complete -F _noxforge_ctl noxforge-ctl
"""
    elif shell == "zsh":
        return f"""#compdef noxforge-ctl

_noxforge_ctl() {{
    local -a commands
    commands=(
        'switch:Switch between Graphite and Obsidian profiles'
        'apply:Apply complete NoxForge setup'
        'setup:Apply complete NoxForge setup'
        'sync:Synchronize entire desktop'
        'accent:Select active Forge accent color or custom WCAG AA hex'
        'status:Display current NoxForge desktop status'
        'flatpak:Manage Flatpak GTK/Libadwaita theme overrides'
        'motion:Manage system-wide Reduced Motion policy'
        'wallpaper:List or apply NoxForge wallpaper variants'
        'preset:Manage named NoxForge configuration presets'
        'fastfetch:Configure Fastfetch Kinetic Studio v2 presets'
        'export:Export current NoxForge configuration state as a JSON preset'
        'import:Import and apply a NoxForge JSON preset file'
        'opacity:Configure transparency and depth'
        'doctor:Inspect installation health and diagnostics'
        'schedule:Manage automated Day/Night profile switching'
        'ecosystem:Opt-in reversible theme synchronization'
        'gui:Launch the NoxForge Control Center GUI'
        'union:Manage KDE Plasma 6.8 Union Style Engine'
        'kwin-csd:Manage reversible KWin 6.8 CSD window rules'
        'decoration:Configure native KDecoration3 vs Aurorae v2 window decorations'
        'applet:Inspect opt-in Plasma 6 Panel-Plasmoid status'
        'repair:Preview or apply safe reversible Doctor Schema 15 repairs'
        'icons:Inspect, verify, or sync Kinetic Iconography'
        'completion:Generate shell autocompletion script'
    )

    if (( CURRENT == 2 )); then
        _describe -t commands 'noxforge-ctl command' commands
    else
        case "$words[2]" in
            switch|apply|setup|sync)
                _values 'profiles' graphite obsidian
                ;;
            accent)
                _values 'accents' {accents_str}
                ;;
            preset)
                _values 'actions' list save apply delete
                ;;
            fastfetch)
                _arguments '--preset[preset]:preset:(main cyber minimal)' '--status' '--dry-run' '--json'
                ;;
            wallpaper)
                _arguments '--list' '--dry-run' '--json' '1:variant:({wallpapers_str})'
                ;;
            flatpak)
                _arguments '--status' '--enable' '--disable' '--dry-run' '--json'
                ;;
            motion)
                _arguments '--status' '--standard' '--reduced' '--dry-run' '--json'
                ;;
            union|kwin-csd)
                _arguments '--enable' '--disable' '--status' '--profile[profile]:profile:(graphite obsidian)' '--dry-run' '--json'
                ;;
            decoration)
                _arguments '--mode[mode]:mode:(status kdecoration aurorae)' '--border-size[border]:size:(none tiny normal large)' '--opacity[opacity]:value:' '--shadow-strength[shadow]:value:' '--forge-notch' '--no-forge-notch' '--accent-rail' '--no-accent-rail' '--profile[profile]:profile:(graphite obsidian)' '--dry-run' '--json'
                ;;
            applet)
                _arguments '--status' '--json'
                ;;
            repair)
                _arguments '--only[repair ids]:ids:({repair_ids_str})' '--list' '--rollback' '--dry-run' '--json'
                ;;
            icons)
                _arguments '--status' '--sync-accent' '--verify' '--dry-run' '--json'
                ;;
            ecosystem)
                if (( CURRENT == 3 )); then
                    _values 'subcommands' status apply restore rollback
                else
                    _arguments '--include-undetected' '--dry-run' '--json' '*:apps:(all {eco_apps_str})'
                fi
                ;;
            completion)
                _values 'shells' bash zsh fish
                ;;
        esac
    fi
}}

_noxforge_ctl "$@"
"""
    elif shell == "fish":
        lines = [
            "# fish completion for noxforge-ctl",
            "complete -c noxforge-ctl -f",
        ]
        for cmd in subcommands:
            lines.append(f'complete -c noxforge-ctl -n "__fish_use_subcommand" -a "{cmd}"')
        lines.append('complete -c noxforge-ctl -n "__fish_seen_subcommand_from switch apply setup sync" -a "graphite obsidian"')
        lines.append(f'complete -c noxforge-ctl -n "__fish_seen_subcommand_from accent" -a "{accents_str}"')
        lines.append('complete -c noxforge-ctl -n "__fish_seen_subcommand_from preset" -a "list save apply delete"')
        lines.append('complete -c noxforge-ctl -n "__fish_seen_subcommand_from fastfetch" -l preset -a "main cyber minimal"')
        lines.append(f'complete -c noxforge-ctl -n "__fish_seen_subcommand_from wallpaper" -a "{wallpapers_str}" -l list -l dry-run -l json')
        lines.append('complete -c noxforge-ctl -n "__fish_seen_subcommand_from flatpak" -l status -l enable -l disable -l dry-run -l json')
        lines.append('complete -c noxforge-ctl -n "__fish_seen_subcommand_from motion" -l status -l standard -l reduced -l dry-run -l json')
        lines.append('complete -c noxforge-ctl -n "__fish_seen_subcommand_from union" -l enable -l disable -l status -l profile -l dry-run -l json')
        lines.append('complete -c noxforge-ctl -n "__fish_seen_subcommand_from kwin-csd" -l enable -l disable -l status -l profile -l dry-run -l json')
        lines.append('complete -c noxforge-ctl -n "__fish_seen_subcommand_from decoration" -l mode -l border-size -l opacity -l shadow-strength -l forge-notch -l no-forge-notch -l accent-rail -l no-accent-rail -l profile -l dry-run -l json')
        lines.append('complete -c noxforge-ctl -n "__fish_seen_subcommand_from applet" -l status -l json')
        lines.append(f'complete -c noxforge-ctl -n "__fish_seen_subcommand_from repair" -l only -a "{repair_ids_str}"')
        lines.append('complete -c noxforge-ctl -n "__fish_seen_subcommand_from repair" -l list -l rollback -l dry-run -l json')
        lines.append('complete -c noxforge-ctl -n "__fish_seen_subcommand_from icons" -l status -l sync-accent -l verify -l dry-run -l json')
        lines.append('complete -c noxforge-ctl -n "__fish_seen_subcommand_from ecosystem" -a "status apply restore rollback"')
        lines.append('complete -c noxforge-ctl -n "__fish_seen_subcommand_from ecosystem" -a "all" -l include-undetected -l dry-run -l json')
        for app in SUPPORTED_ECOSYSTEM_APPS.keys():
            lines.append(f'complete -c noxforge-ctl -n "__fish_seen_subcommand_from ecosystem" -a "{app}"')
        lines.append('complete -c noxforge-ctl -n "__fish_seen_subcommand_from completion" -a "bash zsh fish"')
        return "\n".join(lines) + "\n"
    return ""
