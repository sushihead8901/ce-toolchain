#!/bin/sh
# source this to use the cross toolchain directly:
#   . ./setup-env.sh && arm-wince-mingw32ce-gcc --version
#
# must be run/sourced from within the ce-toolchain checkout (or via bash, where the script locates itself).

_self="${BASH_SOURCE[0]:-$0}"
case "$_self" in
    /*) ;;
    *) _self="$PWD/$_self" ;;
esac
CE_TOOLCHAIN_ROOT="$(cd "$(dirname "$_self")" 2>/dev/null && pwd)/toolchain/cegcc"

if [ ! -x "$CE_TOOLCHAIN_ROOT/bin/arm-wince-mingw32ce-gcc" ]; then
    echo "error: no cross compiler at $CE_TOOLCHAIN_ROOT" >&2
    echo "       run this script from inside the ce-toolchain checkout," >&2
    echo "       e.g.: cd <checkout> && . ./setup-env.sh" >&2
    return 1 2>/dev/null || exit 1
fi

export CE_TOOLCHAIN_ROOT
PATH="$CE_TOOLCHAIN_ROOT/bin:$PATH"
export PATH

# makes plain `cmake -S . -B build` cross-compile: no -DCMAKE_TOOLCHAIN_FILE
# needed while this environment is active. An explicit -D still overrides it,
# and existing build dirs keep whatever they were configured with.
CMAKE_TOOLCHAIN_FILE="${CE_TOOLCHAIN_ROOT%/toolchain/cegcc}/cmake/arm-wince-mingw32ce.cmake"
export CMAKE_TOOLCHAIN_FILE
