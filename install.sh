#!/bin/bash
# usage: ./install.sh [remove], away from the repository it downloads the latest release
set -euo pipefail

repo=https://github.com/oyogi/screen-off-fingerprint
name=screen-off-fingerprint
program=$HOME/.local/libexec/$name
unit=$HOME/.config/systemd/user/$name.service
# empty when the script comes through a pipe
script=${BASH_SOURCE[0]:-}

say() {
    case ${LC_ALL:-${LC_MESSAGES:-${LANG:-}}} in
        pt*) printf '%s\n' "$2" ;;
        *) printf '%s\n' "$1" ;;
    esac
}

fail() {
    say "$1" "$2" >&2
    exit 1
}

# in a function, so that a download cut short runs nothing
main() {
    local from fingers file state

    if [[ -n ${SUDO_USER:-} ]]; then
        fail "Run it without sudo: it is only for your user." \
            "Rode sem o sudo: ele é só para o seu usuário."
    fi

    if [[ ${1:-} == remove ]]; then
        if ! systemctl --user --quiet disable --now $name 2>/dev/null; then
            # a second removal has no unit. an unreachable bus proves nothing
            state=$(systemctl --user is-active $name 2>/dev/null) || true
            if [[ -e $unit || -L $unit || ( $state != inactive && $state != failed ) ]]; then
                fail "Could not stop and disable the service. Check its status and try again." \
                    "Não consegui parar e desativar o serviço. Confira o estado dele e tente de novo."
            fi
        fi
        rm -f "$program" "$unit"
        systemctl --user daemon-reload
        say "Removed. The screen unlocks as before." \
            "Removido. A tela volta a desbloquear como antes."
        return
    fi

    if ! command -v fprintd-list >/dev/null || ! /usr/bin/python3 -Ic "import gi" 2>/dev/null; then
        fail "This needs two packages: fprintd and PyGObject, which is python3-gobject-base on Fedora, python3-gi on Ubuntu and python-gobject on Arch Linux." \
            "Isto precisa de dois pacotes: o fprintd e o PyGObject, que é python3-gobject-base no Fedora, python3-gi no Ubuntu e python-gobject no Arch Linux."
    fi
    if ! fingers=$(fprintd-list "$(id -un)" 2>&1); then
        fail "Linux does not find a fingerprint reader in this computer: $fingers" \
            "O Linux não encontrou um leitor de digital neste computador: $fingers"
    fi

    from=$(dirname "$script")
    if [[ ! -f $script || ! -f $from/$name.service ]]; then
        tmp=$(mktemp -d)
        trap 'rm -rf "$tmp"' EXIT
        from=$tmp
        for file in $name $name.service; do
            if ! curl -fsSL -o "$from/$file" "$repo/releases/latest/download/$file"; then
                fail "Could not download it. Check your connection and try again." \
                    "Não consegui baixar. Confira sua conexão e tente de novo."
            fi
        done
    fi

    install -D -m 755 "$from/$name" "$program"
    install -D -m 644 "$from/$name.service" "$unit"
    systemctl --user daemon-reload
    systemctl --user --quiet enable $name
    systemctl --user restart $name

    if [[ $fingers == *"#0:"* ]]; then
        say "Done! Lock the screen, wait until it turns off and touch the reader, without pressing it." \
            "Pronto! Bloqueie a tela, espere ela apagar e encoste o dedo no leitor, sem apertar."
    else
        say "Installed! Now add your finger in Settings, on the Users page." \
            "Instalado! Agora cadastre seu dedo nas Configurações, na página Usuários."
    fi
}

main "$@"
