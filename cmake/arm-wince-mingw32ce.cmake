# CMake toolchain for arm-wince-mingw32ce (built by ce-toolchain).
#
#   source setup-env.sh   # optional, only needed for direct compiler use
#   cmake -S examples/cmake-app -B build/cmake-app \
#       -DCMAKE_TOOLCHAIN_FILE="$PWD/cmake/arm-wince-mingw32ce.cmake"

set(CMAKE_SYSTEM_NAME WindowsCE)
set(CMAKE_SYSTEM_PROCESSOR armv4i)

get_filename_component(CE_TOOLCHAIN_ROOT
    "${CMAKE_CURRENT_LIST_DIR}/../toolchain/cegcc" ABSOLUTE)
set(TOOLCHAIN_BIN "${CE_TOOLCHAIN_ROOT}/bin")
get_filename_component(CE_PROJECT_ROOT
    "${CMAKE_CURRENT_LIST_DIR}/.." ABSOLUTE)

# Detect which sysroot flavor is overlaid onto the prefix (mirrors
# builder.active_flavor()) and read its CE version, so _WIN32_WCE matches
# what's actually installed (wm5=5.1, wm6=5.2, ce5-standard=5.0).
set(CE_SYSROOTS "${CE_PROJECT_ROOT}/sysroot")
file(MD5 "${CE_TOOLCHAIN_ROOT}/arm-wince-mingw32ce/lib/coredll.lib" CE_ACTIVE_MD5)
file(GLOB CE_STAGED "${CE_SYSROOTS}/*/lib/coredll.lib")
foreach(_lib IN LISTS CE_STAGED)
    file(MD5 "${_lib}" _md5)
    if(_md5 STREQUAL CE_ACTIVE_MD5)
        get_filename_component(_flavor_dir "${_lib}/../.." ABSOLUTE)
        if(EXISTS "${_flavor_dir}/CE_VERSION")
            file(READ "${_flavor_dir}/CE_VERSION" CMAKE_SYSTEM_VERSION)
            string(STRIP "${CMAKE_SYSTEM_VERSION}" CMAKE_SYSTEM_VERSION)
        endif()
        break()
    endif()
endforeach()

if(CMAKE_SYSTEM_VERSION MATCHES "^([0-9]+)\\.([0-9]+)$")
    # "5.2" -> 0x502 = major*256 + minor
    math(EXPR CE_WIN32_WCE
        "${CMAKE_MATCH_1} * 256 + ${CMAKE_MATCH_2}")
    foreach(_lang C CXX)
        # guard: the toolchain file may be included more than once per configure
        string(FIND "${CMAKE_${_lang}_FLAGS_INIT}" "-D_WIN32_WCE=" _pos)
        if(_pos EQUAL -1)
            string(APPEND CMAKE_${_lang}_FLAGS_INIT
                " -D_WIN32_WCE=${CE_WIN32_WCE}")
        endif()
    endforeach()
endif()

set(CMAKE_C_COMPILER   "${TOOLCHAIN_BIN}/arm-wince-mingw32ce-gcc")
set(CMAKE_CXX_COMPILER "${TOOLCHAIN_BIN}/arm-wince-mingw32ce-g++")

# Only search inside the target sysroot; never pick up host programs.
set(CMAKE_FIND_ROOT_PATH "${CE_TOOLCHAIN_ROOT}/arm-wince-mingw32ce")
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
