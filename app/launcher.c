/* Starts the program with the Python that is beside it. A new version that was downloaded (app.new) takes the
   place of the old one first: this is the only moment when nothing in that folder is in use. */
#include <windows.h>
#include <wchar.h>

static void take_new(const wchar_t *dir, const wchar_t *args)
{
    static wchar_t now[32768], new[32768], old[32768];
    const wchar_t *after = wcsstr(args, L"--after ");
    if (after) {
        HANDLE before = OpenProcess(SYNCHRONIZE, FALSE, (DWORD)_wtoi(after + 8));
        if (before) { WaitForSingleObject(before, 30000); CloseHandle(before); }
    }
    swprintf(now, 32768, L"%ls\\app", dir);
    swprintf(new, 32768, L"%ls\\app.new", dir);
    swprintf(old, 32768, L"%ls\\app.old", dir);
    if (GetFileAttributesW(new) == INVALID_FILE_ATTRIBUTES) return;
    if (MoveFileW(now, old) && !MoveFileW(new, now)) MoveFileW(old, now);
}

int WINAPI wWinMain(HINSTANCE self, HINSTANCE before, PWSTR args, int show)
{
    static wchar_t dir[32768], python[32768], line[32768];
    GetModuleFileNameW(NULL, dir, 32000);
    wchar_t *slash = wcsrchr(dir, L'\\');
    if (slash) *slash = 0;
    swprintf(python, 32768, L"%ls\\python\\pythonw.exe", dir);
    if (GetFileAttributesW(python) == INVALID_FILE_ATTRIBUTES) {
        MessageBoxW(NULL,
            L"Estrai prima tutta la cartella dallo zip (tasto destro, \"Estrai tutto\"), poi apri il programma da l\u00ec.\n\n"
            L"Extract the whole folder from the zip first (right click, \"Extract all\"), then open the program from there.",
            L"Keepcase", MB_OK | MB_ICONINFORMATION);
        return 1;
    }
    take_new(dir, args);
    swprintf(line, 32768, L"\"%ls\" -X utf8 \"%ls\\app\\server.py\" %ls", python, dir, args);
    STARTUPINFOW start = { sizeof start };
    PROCESS_INFORMATION made;
    if (!CreateProcessW(python, line, NULL, NULL, FALSE, 0, NULL, dir, &start, &made)) {
        MessageBoxW(NULL, L"Il programma non si avvia.\nThe program does not start.", L"Keepcase", MB_OK | MB_ICONERROR);
        return 1;
    }
    CloseHandle(made.hThread);
    CloseHandle(made.hProcess);
    return 0;
}
