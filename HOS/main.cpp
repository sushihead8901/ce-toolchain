// HOS compiler smoke test: deliberately tiny Windows CE GUI.
#include <windows.h>

static const TCHAR kClassName[] = TEXT("HOSSmokeTest");

static LRESULT CALLBACK SmokeProc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    switch (msg) {
    case WM_PAINT: {
        PAINTSTRUCT ps;
        HDC dc = BeginPaint(hwnd, &ps);
        RECT r;
        GetClientRect(hwnd, &r);
        DrawText(dc, TEXT("HAMANDAIOSE OS"), -1, &r, DT_CENTER | DT_VCENTER | DT_SINGLELINE);
        EndPaint(hwnd, &ps);
        return 0;
    }
    case WM_LBUTTONDOWN:
        MessageBox(hwnd, TEXT("Button input works"), TEXT("HOS test"), MB_OK);
        return 0;
    case WM_DESTROY:
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProc(hwnd, msg, wp, lp);
}

int WINAPI WinMain(HINSTANCE instance, HINSTANCE, LPTSTR, int show) {
    WNDCLASS wc;
    ZeroMemory(&wc, sizeof(wc));
    wc.lpfnWndProc = SmokeProc;
    wc.hInstance = instance;
    wc.lpszClassName = kClassName;
    wc.hbrBackground = (HBRUSH)GetStockObject(WHITE_BRUSH);
    if (!RegisterClass(&wc)) return 1;

    HWND hwnd = CreateWindow(kClassName, TEXT("HOS smoke test"),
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
