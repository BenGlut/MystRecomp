/* HD Views (from your disc): before the game starts, make the HD views with tools/assets/myst_hdviews.py from the disc the player
 * selected, then point the framework's gpu_still_hd at them. The launcher shows the progress and a Cancel button; views that are
 * ready cost one small file read.
 *
 * The process handling follows CrashBandicoot3Recomp's crash3_hd_textures.cpp (same author and licence).
 * The step runs on the launcher's worker thread: SDL's process and IOStream calls used here are documented as safe from any thread. */
#include <SDL3/SDL.h>

#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <map>
#include <string>
#include <vector>

#include "gpu_still_hd.h"
#include "mod_packages.h"
#include "mod_plugins.h"
#include "psx_path_utf8.h"

namespace fs = std::filesystem;
using namespace PSXRecompV4;

namespace {

constexpr const char* kTool = "myst_hdviews.py";
/* The start of made.txt: VERSION in myst_hdviews.py. */
constexpr const char* kStamp = "; made by myst_hdviews.py version=1 ";
#ifdef _WIN32
constexpr const char* kStillTool = "myst-still-tool.exe";
#else
constexpr const char* kStillTool = "myst-still-tool";
#endif

/* Kept for activate(), which gets no context. */
fs::path pack_dir;
const fs::path& set_pack_dir(const ModPrepareContext& context) {
    return pack_dir = context.application_dir / "mods" / "hd-views";
}

bool up_to_date(const fs::path& pack) {
    std::error_code ec;
    if (!fs::is_regular_file(pack / "index.bin", ec)) return false;
    std::ifstream file(pack / "made.txt");
    std::string line;
    return std::getline(file, line) && line.rfind(kStamp, 0) == 0;
}

fs::path find_tool(const fs::path& app) {
    std::error_code ec;
    for (const fs::path& dir : {app / ".." / "tools" / "assets", app / "tools" / "assets"})
        if (fs::is_regular_file(dir / kTool, ec)) return dir / kTool;
    /* Written into the program by the compiler: on Windows a folder with an accent may not be UTF-8 here, and u8path then throws. */
    try {
        const fs::path dir = fs::u8path(MYST_SOURCE_DIR) / "tools" / "assets";
        if (fs::is_regular_file(dir / kTool, ec)) return dir / kTool;
    } catch (const std::exception&) {}
    return {};
}

SDL_Process* start(const std::vector<std::string>& args) {
    std::vector<const char*> argv;
    for (const std::string& arg : args) argv.push_back(arg.c_str());
    argv.push_back(nullptr);
    const SDL_PropertiesID props = SDL_CreateProperties();
    SDL_SetPointerProperty(props, SDL_PROP_PROCESS_CREATE_ARGS_POINTER, argv.data());
    SDL_SetNumberProperty(props, SDL_PROP_PROCESS_CREATE_STDIN_NUMBER, SDL_PROCESS_STDIO_APP);
    SDL_SetNumberProperty(props, SDL_PROP_PROCESS_CREATE_STDOUT_NUMBER, SDL_PROCESS_STDIO_APP);
    SDL_SetBooleanProperty(props, SDL_PROP_PROCESS_CREATE_STDERR_TO_STDOUT_BOOLEAN, true);
#ifdef _WIN32
    /* No console window. Elsewhere this flag would lose the exit code. */
    SDL_SetBooleanProperty(props, SDL_PROP_PROCESS_CREATE_BACKGROUND_BOOLEAN, true);
#endif
    SDL_Process* process = SDL_CreateProcessWithProperties(props);
    SDL_DestroyProperties(props);
    return process;
}

/* The Python that built the game, the one beside the game (it is found where the first path is damaged, or the kit was moved),
 * then the usual names. */
SDL_Process* start_tool(std::vector<std::string> args, const fs::path& app) {
    std::vector<std::string> pythons;
    if (const char* env = std::getenv("RETCOMM_PYTHON")) pythons.push_back(env);
    pythons.push_back(MYST_PYTHON);
    std::error_code ec;
    for (const char* name : {"python.exe", "bin/python3"}) {
        const fs::path python = app / "overlay_toolchain" / "python" / name;
        if (fs::is_regular_file(python, ec)) pythons.push_back(psx_path::utf8(python));
    }
    pythons.insert(pythons.end(), {"python3", "python"});
    for (const std::string& python : pythons) {
        args[0] = python;
        if (SDL_Process* process = start(args)) return process;
    }
    return nullptr;
}

/* Closing the tool's stdin asks it to stop: it ends its own helpers and removes
 * its working files. Kill it only if it does not answer. */
void stop(SDL_Process* process) {
    if (SDL_IOStream* in = SDL_GetProcessInput(process)) SDL_CloseIO(in);
    for (int i = 0; i < 50; ++i) {
        if (SDL_WaitProcess(process, false, nullptr)) return;
        SDL_Delay(100);
    }
    SDL_KillProcess(process, true);
    SDL_WaitProcess(process, true, nullptr);
}

bool run_tool(SDL_Process* process, const ModPrepareProgress& progress, std::string& reason) {
    SDL_IOStream* out = SDL_GetProcessOutput(process);
    float fraction = -1.0f;
    std::string text = "Starting", line, last;
    for (;;) {
        char buffer[512];
        const size_t size = out ? SDL_ReadIO(out, buffer, sizeof buffer) : 0;
        for (size_t i = 0; i < size; ++i) {
            if (buffer[i] != '\n') { line += buffer[i]; continue; }
            if (!line.empty() && line.back() == '\r') line.pop_back();
            const size_t space = line.find(' ');
            if (line[0] == '@' && space != std::string::npos) {
                fraction = (float)std::atof(line.c_str() + 1);
                text = line.substr(space + 1);
            } else if (!line.empty()) {
                last = line;
                std::fprintf(stderr, "myst_hdviews: %s\n", line.c_str());
            }
            line.clear();
        }
        if (!progress(fraction, text)) {
            stop(process);
            reason = "Canceled. Press Play to go on, or turn HD Views off.";
            return false;
        }
        if (size) continue;
        if (SDL_GetIOStatus(out) != SDL_IO_STATUS_NOT_READY && SDL_WaitProcess(process, false, nullptr)) {
            /* The tool's last step; SDL gives no exit code for a background process. */
            if (fraction >= 1.0f) return true;
            reason = "The HD views could not be made: " + (last.empty() ? "the tool stopped" : last) +
                     "\nTurn HD Views off to play without them.";
            return false;
        }
        SDL_Delay(50);
    }
}

bool prepare(const ModPrepareContext& context, std::map<std::string, fs::path>&, std::string& reason) {
    const fs::path pack = set_pack_dir(context);
    if (up_to_date(pack)) return true;
    if (!context.progress) { /* netplay, or no launcher: never hold the start without a progress view */
        std::fprintf(stderr, "myst.hd-views: the views are not ready; start once from the launcher to make them\n");
        return true;
    }
    const fs::path script = find_tool(context.application_dir);
    std::error_code ec;
    const fs::path still = context.application_dir / kStillTool;
    if (script.empty() || !fs::is_regular_file(still, ec)) {
        reason = "A file of HD Views is missing: set the game up again, or turn HD Views off.";
        return false;
    }
    SDL_Process* process = start_tool({"", "-I", "-B", psx_path::utf8(script), psx_path::utf8(context.disc_path),
                                       "--out", psx_path::utf8(pack), "--tool", psx_path::utf8(still),
                                       "--ai-cache", psx_path::utf8(context.cache_root / "myst-hd"), "--launcher"},
                                      context.application_dir);
    if (!process) {
        reason = "Python 3 was not found. Install it, or turn HD Views off to play without them.";
        return false;
    }
    const bool ok = run_tool(process, context.progress, reason);
    SDL_DestroyProcess(process);
    return ok;
}

bool cached(const ModPrepareContext& context, std::map<std::string, fs::path>&, std::string& reason) {
    if (up_to_date(set_pack_dir(context))) return true;
    reason = "the HD views are not ready";
    return false;
}

void activate() {
    if (!pack_dir.empty() && up_to_date(pack_dir)) gpu_still_hd_use(psx_path::utf8(pack_dir).c_str());
}

const bool registered = mod_register_media_preparer("myst.hd-views", prepare, cached) &&
                        psx_mod_register_activation_plugin("myst.hd-views", activate);

} // namespace
