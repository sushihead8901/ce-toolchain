// Hamandaiose OS bicycle dashboard preview for Windows CE 5.0.
// This is a UI-only prototype: GPS, speed, battery, and cadence are placeholders.
#include <windows.h>

static bool g_secondPage = false;
static const TCHAR kClassName[] = TEXT("HamandaioseOS");

static void DrawTextAt(HDC dc, int x, int y, LPCTSTR value, COLORREF color, int height) {
    SetTextColor(dc, color);
    SetBkMode(dc, TRANSPARENT);

    LOGFONT lf;
    ZeroMemory(&lf, sizeof(lf));
    lf.lfHeight = height;
    lf.lfWeight = FW_NORMAL;
    lf.lfCharSet = DEFAULT_CHARSET;
    lf.lfOutPrecision = OUT_DEFAULT_PRECIS;
    lf.lfClipPrecision = CLIP_DEFAULT_PRECIS;
    lf.lfQuality = DEFAULT_QUALITY;
    lf.lfPitchAndFamily = DEFAULT_PITCH | FF_SWISS;
    lstrcpy(lf.lfFaceName, TEXT("Arial"));

    HFONT font = CreateFontIndirect(&lf);
    HFONT old = (HFONT)SelectObject(dc, font);
    ExtTextOut(dc, x, y, 0, NULL, value, lstrlen(value), NULL);
    SelectObject(dc, old);
    if (font) DeleteObject(font);
}

static void FillPanel(HDC dc, int left, int top, int right, int bottom, COLORREF color) {
    HBRUSH brush = CreateSolidBrush(color);
    RECT r = { left, top, right, bottom };
    FillRect(dc, &r, brush);
    DeleteObject(brush);
}

static LRESULT CALLBACK HOSProc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    switch (msg) {
    case WM_PAINT: {
        PAINTSTRUCT ps;
        HDC dc = BeginPaint(hwnd, &ps);
        FillPanel(dc, 0, 0, 480, 272, RGB(12, 16, 22));
        DrawTextAt(dc, 14, 8, TEXT("HAMANDAIOSE OS  |  BIKE EDITION"), RGB(235, 240, 245), 18);
        DrawTextAt(dc, 370, 10, TEXT("DEMO"), RGB(90, 190, 220), 14);

        if (!g_secondPage) {
            FillPanel(dc, 12, 38, 204, 174, RGB(28, 36, 46));
            DrawTextAt(dc, 24, 48, TEXT("SPEED"), RGB(150, 165, 180), 14);
            DrawTextAt(dc, 24, 70, TEXT("-- MPH"), RGB(245, 245, 245), 38);
            DrawTextAt(dc, 24, 132, TEXT("GPS: NOT CONNECTED"), RGB(240, 190, 80), 13);

            FillPanel(dc, 214, 38, 468, 174, RGB(28, 36, 46));
            DrawTextAt(dc, 228, 48, TEXT("MAP PREVIEW"), RGB(150, 165, 180), 14);
            DrawTextAt(dc, 228, 88, TEXT("MAP DATA NOT LOADED"), RGB(115, 130, 145), 16);
            DrawTextAt(dc, 228, 118, TEXT("GPS integration pending"), RGB(115, 130, 145), 13);
        } else {
            FillPanel(dc, 12, 38, 468, 174, RGB(28, 36, 46));
            DrawTextAt(dc, 28, 52, TEXT("RIDE DASHBOARD"), RGB(150, 165, 180), 14);
            DrawTextAt(dc, 28, 82, TEXT("-- MPH"), RGB(245, 245, 245), 38);
            DrawTextAt(dc, 250, 88, TEXT("TRIP  --.- MI"), RGB(220, 225, 230), 20);
            DrawTextAt(dc, 28, 140, TEXT("CADENCE  -- RPM"), RGB(100, 190, 220), 16);
        }

        FillPanel(dc, 12, 184, 468, 222, RGB(28, 36, 46));
        DrawTextAt(dc, 24, 194, TEXT("BATTERY  --%"), RGB(170, 185, 195), 15);
        DrawTextAt(dc, 238, 194, TEXT("SENSORS: DEMO ONLY"), RGB(170, 185, 195), 15);

        FillPanel(dc, 12, 232, 232, 264, RGB(45, 65, 82));
        FillPanel(dc, 248, 232, 468, 264, RGB(45, 65, 82));
        DrawTextAt(dc, 82, 239, TEXT("PAGE"), RGB(245, 245, 245), 16);
        DrawTextAt(dc, 318, 239, TEXT("MENU"), RGB(245, 245, 245), 16);
        EndPaint(hwnd, &ps);
        return 0;
    }
    case WM_LBUTTONDOWN: {
        int x = LOWORD(lp);
        int y = HIWORD(lp);
        if (y >= 225 && x < 240) {
            g_secondPage = !g_secondPage;
            InvalidateRect(hwnd, NULL, TRUE);
        } else if (y >= 225 && x >= 240) {
            MessageBox(hwnd, TEXT("Settings and live sensors are not implemented yet."),
                       TEXT("Hamandaiose OS"), MB_OK);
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
    wc.lpfnWndProc = HOSProc;
    wc.hInstance = instance;
    wc.lpszClassName = kClassName;
    wc.hbrBackground = (HBRUSH)GetStockObject(BLACK_BRUSH);
    if (!RegisterClass(&wc)) return 1;

    HWND hwnd = CreateWindow(kClassName, TEXT("Hamandaiose OS"),
        WS_POPUP | WS_VISIBLE, 0, 0, 480, 272,
        NULL, NULL, instance, NULL);
    if (!hwnd) return 2;

    ShowWindow(hwnd, show);
    UpdateWindow(hwnd);
    MSG msg;
    while (GetMessage(&msg, NULL, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessage(&msg);
    }
    return (int)msg.wParam;
}
