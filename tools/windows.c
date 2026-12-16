/* Portable x64 console launcher. Links to CPython's embeddable runtime. */
typedef unsigned short Wide;
__declspec(dllimport) Wide *GetCommandLineW(void);
__declspec(dllimport) Wide **CommandLineToArgvW(const Wide *, int *);
__declspec(dllimport) int Py_Main(int, Wide **);
__declspec(dllimport) void ExitProcess(unsigned);
static Wide *args[32772];

void start(void) {
    int count = 0;
    Wide **input = CommandLineToArgvW(GetCommandLineW(), &count);
    if (!input || count < 1 || count > 32768) ExitProcess(2);
    args[0] = input[0];
    args[1] = L"-m";
    args[2] = L"eye";
    for (int i = 1; i < count; ++i) args[i+2] = input[i];
    ExitProcess(Py_Main(count + 2, args));
}
