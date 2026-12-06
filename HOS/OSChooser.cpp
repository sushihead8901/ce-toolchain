// Hamandaiose OS dual-boot chooser prototype for Windows CE 5.0.
#include <windows.h>

static const TCHAR kClassName[] = TEXT("HOS_OS_Chooser");
static const TCHAR kMagellanPath[] = TEXT("\\APP\\navigator.exe");
static const TCHAR kHOSPath[] = TEXT("\\HOS\\MODULES\\HOS-BikePreview.exe");

static void DrawLabel(HDC dc, int x, int y, LPCTSTR text, COLORREF color, int height) {
    SetTextColor(dc, color);
    SetBkMode(dc, TRANSPARENT);
    LOGFONT lf;
    ZeroMemory(&lf, sizeof(lf));
    lf.lfHeight = height;
    lf.lfWeight = FW_BOLD;
    lf.lfCharSet = DEFAULT_CHARSET;
    lf.lfOutPrecision = OUT_DEFAULT_PRECIS;
    lf.lfClipPrecision = CLIP_DEFAULT_PRECIS;
    lf.lfQuality = DEFAULT_QUALITY;
    lf.lfPitchAndFamily = DEFAULT_PITCH | FF_SWISS;
    lstrcpy(lf.lfFaceName, TEXT("Arial"));
    HFONT font = CreateFontIndirect(&lf);
    HFONT old = (HFONT)SelectObject(dc, font);
    ExtTextOut(dc, x, y, 0, NULL, text, lstrlen(text), NULL);
    SelectObject(dc, old);
    if (font) DeleteObject(font);
}

static void Panel(HDC dc, int l, int t, int r, int b, COLORREF color) {
    HBRUSH brush = CreateSolidBrush(color);
    RECT rect = { l, t, r, b };
    FillRect(dc, &rect, brush);
    DeleteObject(brush);
}

static BOOL LaunchApp(LPCTSTR path, LPCTSTR displayName, HWND owner) {
    STARTUPINFO si;
    PROCESS_INFORMATION pi;
    ZeroMemory(&si, sizeof(si));
    ZeroMemory(&pi, sizeof(pi));
    si.cb = sizeof(si);

    if (!CreateProcess(path, NULL, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
        TCHAR message[160];
        wsprintf(message, TEXT("Could not start %s. Check that this file exists:\\n%s"),
                 displayName, path);
        MessageBox(owner, message, TEXT("Hamandaiose OS Chooser"), MB_OK | MB_ICONEXCLAMATION);
        return FALSE;
    }

    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return TRUE;
}

static LRESULT CALLBACK ChooserProc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    switch (msg) {
    case WM_PAINT: {
        PAINTSTRUCT ps;
        HDC dc = BeginPaint(hwnd, &ps);
        Panel(dc, 0, 0, 480, 272, RGB(12, 16, 22));
        DrawLabel(dc, 132, 24, TEXT("CHOOSE AN OS"), RGB(245, 248, 250), 26);
        DrawLabel(dc, 92, 62, TEXT("Select the system to start"), RGB(155, 170, 185), 14);

        Panel(dc, 24, 104, 232, 222, RGB(38, 75, 105));
        Panel(dc, 248, 104, 456, 222, RGB(35, 92, 76));
        DrawLabel(dc, 70, 151, TEXT("MagellanGPS"), RGB(255, 255, 255), 22);
        DrawLabel(dc, 272, 151, TEXT("HamandaioseOS"), RGB(255, 255, 255), 19);
        DrawLabel(dc, 70, 190, TEXT("Original navigation"), RGB(210, 225, 238), 12);
        DrawLabel(dc, 286, 190, TEXT("Bike dashboard"), RGB(210, 235, 225), 12);
        DrawLabel(dc, 100, 244, TEXT("Choose an option to continue"), RGB(115, 130, 145), 12);
        EndPaint(hwnd, &ps);
        return 0;
    }
    case WM_LBUTTONDOWN: {
        int x = LOWORD(lp);
        int y = HIWORD(lp);
        if (y >= 104 && y <= 222 && x >= 24 && x < 240) {
            if (LaunchApp(kMagellanPath, TEXT("MagellanGPS"), hwnd))
                PostQuitMessage(0);
        } else if (y >= 104 && y <= 222 && x >= 248 && x < 456) {
            if (LaunchApp(kHOSPath, TEXT("HamandaioseOS"), hwnd))
                PostQuitMessage(0);
        }
        return 0;
    }
    case WM_DESTROY:
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProc(hwnd, msg, wp, lp);
}

int WINAPI WinMain(HINSTANCE instance, HINSTANCE, LPTSTR, int show) {
    WNDCLASS wc;
    ZeroMemory(&wc, sizeof(wc));
    wc.lpfnWndProc = ChooserProc;
    wc.hInstance = instance;
    wc.lpszClassName = kClassName;
    wc.hbrBackground = (HBRUSH)GetStockObject(BLACK_BRUSH);
    if (!RegisterClass(&wc)) return 1;

    HWND hwnd = CreateWindow(kClassName, TEXT("Choose an OS"),
        WS_POPUP | WS_VISIBLE, 0, 0, 480, 272,
        NULL, NULL, instance, NULL);
    if (!hwnd) return 2;

    ShowWindow(hwnd, show);
    UpdateWindow(hwnd);
    MSG message;
    while (GetMessage(&message, NULL, 0, 0) > 0) {
        TranslateMessage(&message);
        DispatchMessage(&message);
    }
    return (int)message.wParam;
}
