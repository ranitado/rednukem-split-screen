// UWP / Xbox entry point.
//
// SDL's WinRT backend owns the CoreApplication/CoreWindow lifecycle; it calls
// SDL_main() (the engine's main() in sdlayer.cpp, renamed by SDL_main.h) on
// its own thread once the window is ready.
//
// This is the only file compiled with /ZW (C++/CX); everything else is plain C/C++.

#include "SDL2/SDL_main.h"
#include <wrl.h>

#if !defined(__cplusplus_winrt)
#error uwp_main.cpp must be compiled with /ZW (CompileAsWinRT=true).
#endif

#pragma warning(disable : 4447) // 'main' signature found without threading model
#pragma comment(lib, "runtimeobject.lib")

#include <string>

static std::string uwp_utf8(Platform::String ^ s)
{
    if (s == nullptr || s->Length() == 0)
        return std::string();
    int const len = WideCharToMultiByte(CP_UTF8, 0, s->Data(), (int)s->Length(), nullptr, 0, nullptr, nullptr);
    std::string out(len, '\0');
    WideCharToMultiByte(CP_UTF8, 0, s->Data(), (int)s->Length(), &out[0], len, nullptr, nullptr);
    return out;
}

// Paths for the engine (declared in source/build/include/compat.h).
extern "C" char const *uwp_get_local_folder(void)
{
    static std::string path = uwp_utf8(Windows::Storage::ApplicationData::Current->LocalFolder->Path);
    return path.empty() ? nullptr : path.c_str();
}

extern "C" char const *uwp_get_install_folder(void)
{
    static std::string path = uwp_utf8(Windows::ApplicationModel::Package::Current->InstalledLocation->Path);
    return path.empty() ? nullptr : path.c_str();
}

// Same rule SDL-uwp-gl (uwp_get_width/height, used for the window size) and Mesa-UWP
// (GetClientRect shim, used for the GL framebuffer size) follow, so the engine renders
// at exactly the size of the surface it draws to:
//  - Xbox: the console's current HDMI output mode, in raw pixels;
//  - elsewhere: the CoreWindow bounds scaled by the display's resolution scale.
// Refresh rate of the HDMI output mode, captured by uwp_get_screen_size() (Xbox only;
// 0 when unknown). SDL's WinRT display modes don't carry a reliable rate.
static double uwp_refresh_rate;

extern "C" double uwp_get_refresh_rate(void)
{
    return uwp_refresh_rate;
}

// WinRT display objects may only be touched on the UI thread, hence the dispatcher
// round trip (the engine already runs on that thread, so it just runs inline).
extern "C" int uwp_get_screen_size(int *w, int *h)
{
    using namespace Windows::UI::Core;

    int rw = 0, rh = 0;
    volatile bool finished = false;

    auto work = ref new DispatchedHandler([&rw, &rh, &finished]() {
        try
        {
            auto const family = Windows::System::Profile::AnalyticsInfo::VersionInfo->DeviceFamily;
            if (family == L"Windows.Xbox")
            {
                auto const hdi = Windows::Graphics::Display::Core::HdmiDisplayInformation::GetForCurrentView();
                if (hdi)
                {
                    auto const mode = hdi->GetCurrentDisplayMode();
                    rw = (int)mode->ResolutionWidthInRawPixels;
                    rh = (int)mode->ResolutionHeightInRawPixels;
                    uwp_refresh_rate = mode->RefreshRate;
                }
            }

            if (rw <= 0 || rh <= 0)
            {
                float const scale = (float)Windows::Graphics::Display::DisplayInformation::GetForCurrentView()->ResolutionScale / 100.f;
                auto const bounds = CoreWindow::GetForCurrentThread()->Bounds;
                rw = (int)(bounds.Width * scale);
                rh = (int)(bounds.Height * scale);
            }
        }
        catch (Platform::Exception ^)
        {
            rw = rh = 0;
        }
        finished = true;
    });

    try
    {
        Windows::ApplicationModel::Core::CoreApplication::MainView->CoreWindow->Dispatcher->RunAsync(CoreDispatcherPriority::Normal, work);
    }
    catch (Platform::Exception ^)
    {
        return 0;
    }

    CoreWindow ^ const current = CoreWindow::GetForCurrentThread();
    while (!finished)
    {
        if (current)
            current->Dispatcher->ProcessEvents(CoreProcessEventsOption::ProcessAllIfPresent);
        else
            SwitchToThread();
    }

    if (rw <= 0 || rh <= 0)
        return 0;

    *w = rw;
    *h = rh;
    return 1;
}

// UWP apps can't start processes, so "relaunch the exe" becomes "ask the system to
// restart this app". Returns 1 if the restart was accepted: the system then closes the
// app and starts it again (no launch arguments; callers pass state through a file).
extern "C" int uwp_request_restart(void)
{
    using namespace Windows::ApplicationModel::Core;
    using namespace Windows::Foundation;

    volatile bool finished = false;
    AppRestartFailureReason reason = AppRestartFailureReason::Other;

    try
    {
        auto op = CoreApplication::RequestRestartAsync(L"");
        op->Completed = ref new AsyncOperationCompletedHandler<AppRestartFailureReason>(
            [&reason, &finished](IAsyncOperation<AppRestartFailureReason> ^ o, AsyncStatus status) {
                if (status == AsyncStatus::Completed)
                    reason = o->GetResults();
                finished = true;
            });
    }
    catch (Platform::Exception ^)
    {
        return 0;
    }

    // Blocking .get() isn't allowed on the UI thread; pump its events instead.
    Windows::UI::Core::CoreWindow ^ const current = Windows::UI::Core::CoreWindow::GetForCurrentThread();
    while (!finished)
    {
        if (current)
            current->Dispatcher->ProcessEvents(Windows::UI::Core::CoreProcessEventsOption::ProcessAllIfPresent);
        else
            SwitchToThread();
    }

    return reason == AppRestartFailureReason::RestartPending;
}

#ifdef REDNUKEM_DEVFEEDBACK
// Development builds only (source/rr/src/devfeedback.cpp): the feedback editor's text goes through
// the system's text input, so the Xbox on-screen keyboard can type it. With no XAML text box, a
// CoreTextEditContext is what the system keyboard talks to. Its events come in on this thread
// while SDL pumps the CoreWindow's events (the engine runs on the CoreWindow's thread).
// Typed text arrives as TextUpdating; Backspace, Enter and Esc arrive as key presses, which the
// editor handles (and passes back here with uwp_feedback_text_set).

static Windows::UI::Text::Core::CoreTextEditContext ^ fb_context;
static std::wstring fb_text;
static Windows::UI::Text::Core::CoreTextRange fb_selection;
static bool fb_textChanged, fb_keyboardShown;
static Windows::Foundation::EventRegistrationToken fb_showingToken, fb_hidingToken;

static std::wstring fb_wide(char const *utf8)
{
    if (!utf8 || !*utf8)
        return std::wstring();
    int const len = MultiByteToWideChar(CP_UTF8, 0, utf8, -1, nullptr, 0);
    if (len <= 1)
        return std::wstring();
    std::wstring out(len - 1, L'\0');
    MultiByteToWideChar(CP_UTF8, 0, utf8, -1, &out[0], len);
    return out;
}

static int fb_clampPos(int pos)
{
    return pos < 0 ? 0 : pos > (int)fb_text.size() ? (int)fb_text.size() : pos;
}

static Windows::UI::Text::Core::CoreTextRange fb_range(int start, int end)
{
    Windows::UI::Text::Core::CoreTextRange r;
    r.StartCaretPosition = start;
    r.EndCaretPosition = end;
    return r;
}

// 1: the system text input is up (call uwp_feedback_text_end later); 0: not available here.
extern "C" int uwp_feedback_text_begin(void)
{
    using namespace Windows::UI::Text::Core;
    using namespace Windows::Foundation;

    fb_text.clear();
    fb_selection = fb_range(0, 0);
    fb_textChanged = false;
    try
    {
        CoreTextEditContext ^ const context = CoreTextServicesManager::GetForCurrentView()->CreateEditContext();
        context->InputScope = CoreTextInputScope::Text;
        context->InputPaneDisplayPolicy = CoreTextInputPaneDisplayPolicy::Manual;  // shown with uwp_feedback_text_show

        context->TextRequested += ref new TypedEventHandler<CoreTextEditContext ^, CoreTextTextRequestedEventArgs ^>(
            [](CoreTextEditContext ^, CoreTextTextRequestedEventArgs ^ args) {
                int const start = fb_clampPos(args->Request->Range.StartCaretPosition);
                int const end = fb_clampPos(args->Request->Range.EndCaretPosition);
                args->Request->Text = ref new Platform::String(fb_text.data() + start, end > start ? end - start : 0);
            });
        context->SelectionRequested += ref new TypedEventHandler<CoreTextEditContext ^, CoreTextSelectionRequestedEventArgs ^>(
            [](CoreTextEditContext ^, CoreTextSelectionRequestedEventArgs ^ args) { args->Request->Selection = fb_selection; });
        context->TextUpdating += ref new TypedEventHandler<CoreTextEditContext ^, CoreTextTextUpdatingEventArgs ^>(
            [](CoreTextEditContext ^, CoreTextTextUpdatingEventArgs ^ args) {
                int const start = fb_clampPos(args->Range.StartCaretPosition);
                int const end = fb_clampPos(args->Range.EndCaretPosition);
                Platform::String ^ const text = args->Text;
                fb_text.replace(start, end > start ? end - start : 0, text ? text->Data() : L"", text ? text->Length() : 0);
                fb_selection = fb_range(fb_clampPos(args->NewSelection.StartCaretPosition), fb_clampPos(args->NewSelection.EndCaretPosition));
                fb_textChanged = true;
                args->Result = CoreTextTextUpdatingResult::Succeeded;
            });
        context->SelectionUpdating += ref new TypedEventHandler<CoreTextEditContext ^, CoreTextSelectionUpdatingEventArgs ^>(
            [](CoreTextEditContext ^, CoreTextSelectionUpdatingEventArgs ^ args) {
                fb_selection = fb_range(fb_clampPos(args->Selection.StartCaretPosition), fb_clampPos(args->Selection.EndCaretPosition));
            });
        context->LayoutRequested += ref new TypedEventHandler<CoreTextEditContext ^, CoreTextLayoutRequestedEventArgs ^>(
            [](CoreTextEditContext ^, CoreTextLayoutRequestedEventArgs ^ args) {
                // The text box is drawn by the game; the window is the best answer there is.
                Windows::UI::Core::CoreWindow ^ const window = Windows::UI::Core::CoreWindow::GetForCurrentThread();
                if (window)
                {
                    Rect const bounds = window->Bounds;
                    args->Request->LayoutBounds->ControlBounds = bounds;
                    args->Request->LayoutBounds->TextBounds = Rect(bounds.X, bounds.Y + bounds.Height * 0.75f, bounds.Width, bounds.Height * 0.2f);
                }
            });

        auto const pane = Windows::UI::ViewManagement::InputPane::GetForCurrentView();
        fb_showingToken = pane->Showing += ref new TypedEventHandler<Windows::UI::ViewManagement::InputPane ^, Windows::UI::ViewManagement::InputPaneVisibilityEventArgs ^>(
            [](Windows::UI::ViewManagement::InputPane ^, Windows::UI::ViewManagement::InputPaneVisibilityEventArgs ^) { fb_keyboardShown = true; });
        fb_hidingToken = pane->Hiding += ref new TypedEventHandler<Windows::UI::ViewManagement::InputPane ^, Windows::UI::ViewManagement::InputPaneVisibilityEventArgs ^>(
            [](Windows::UI::ViewManagement::InputPane ^, Windows::UI::ViewManagement::InputPaneVisibilityEventArgs ^) { fb_keyboardShown = false; });

        fb_context = context;
        fb_context->NotifyFocusEnter();
        return 1;
    }
    catch (Platform::Exception ^)
    {
        fb_context = nullptr;
        return 0;
    }
}

extern "C" void uwp_feedback_text_end(void)
{
    try
    {
        auto const pane = Windows::UI::ViewManagement::InputPane::GetForCurrentView();
        pane->TryHide();
        pane->Showing -= fb_showingToken;
        pane->Hiding -= fb_hidingToken;
        if (fb_context)
            fb_context->NotifyFocusLeave();
    }
    catch (Platform::Exception ^)
    {
    }
    fb_context = nullptr;
    fb_keyboardShown = false;
    fb_text.clear();
}

// Asks for the on-screen keyboard.
extern "C" void uwp_feedback_text_show(void)
{
    try
    {
        if (fb_context)
            fb_context->NotifyFocusEnter();
        Windows::UI::ViewManagement::InputPane::GetForCurrentView()->TryShow();
    }
    catch (Platform::Exception ^)
    {
    }
}

// 1 and the whole text (UTF-8) when it changed since the last call.
extern "C" int uwp_feedback_text_poll(char *buf, int size)
{
    if (!fb_textChanged || size <= 0)
        return 0;
    fb_textChanged = false;
    std::string const utf8 = fb_text.empty() ? std::string() : uwp_utf8(ref new Platform::String(fb_text.data(), (unsigned)fb_text.size()));
    int n = (int)utf8.size() < size - 1 ? (int)utf8.size() : size - 1;
    while (n > 0 && n < (int)utf8.size() && ((unsigned char)utf8[n] & 0xc0) == 0x80)
        --n;  // never half a character
    memcpy(buf, utf8.data(), n);
    buf[n] = 0;
    return 1;
}

// The editor changed the text itself (Backspace, a new line, the text it opened with).
extern "C" void uwp_feedback_text_set(char const *utf8)
{
    int const oldLength = (int)fb_text.size();
    fb_text = fb_wide(utf8);
    int const length = (int)fb_text.size();
    fb_selection = fb_range(length, length);
    fb_textChanged = false;
    try
    {
        if (fb_context)
            fb_context->NotifyTextChanged(fb_range(0, oldLength), length, fb_selection);
    }
    catch (Platform::Exception ^)
    {
    }
}

extern "C" int uwp_feedback_keyboard_visible(void)
{
    try
    {
        return Windows::UI::ViewManagement::InputPane::GetForCurrentView()->Visible || fb_keyboardShown;
    }
    catch (Platform::Exception ^)
    {
        return fb_keyboardShown;
    }
}

// "0.12.0.25 (Ranitado.RednukemSplitScreen.Dev)" for the report's build line.
extern "C" char const *uwp_get_package_version(void)
{
    static std::string version;
    if (version.empty())
    {
        try
        {
            auto const id = Windows::ApplicationModel::Package::Current->Id;
            auto const v = id->Version;
            char buf[160];
            snprintf(buf, sizeof(buf), "%u.%u.%u.%u (%s)", (unsigned)v.Major, (unsigned)v.Minor, (unsigned)v.Build, (unsigned)v.Revision,
                     uwp_utf8(id->Name).c_str());
            version = buf;
        }
        catch (Platform::Exception ^)
        {
            version = "unknown";
        }
    }
    return version.c_str();
}
#endif  // REDNUKEM_DEVFEEDBACK

#ifdef REDNUKEM_DEVFEEDBACK
#include <vector>
#include <cstdio>

// Test aid (dev builds): the words in LocalState\cmdline.txt go on the command line, once (the file is
// deleted as it is read, so the next start is an ordinary one). "..." keeps spaces in a word.
static std::vector<std::string> uwp_cmdline_words(void)
{
    std::vector<std::string> words;
    char const *const folder = uwp_get_local_folder();
    if (!folder)
        return words;
    std::string const path = std::string(folder) + "\\cmdline.txt";
    FILE *const f = fopen(path.c_str(), "rb");
    if (!f)
        return words;
    std::string text;
    char buf[512];
    size_t n;
    while ((n = fread(buf, 1, sizeof(buf), f)) > 0)
        text.append(buf, n);
    fclose(f);
    remove(path.c_str());

    std::string word;
    bool inWord = false, quoted = false;
    for (char const c : text)
    {
        if (c == '"')
            quoted = !quoted, inWord = true;
        else if (!quoted && (c == ' ' || c == '\t' || c == '\r' || c == '\n'))
        {
            if (inWord)
                words.push_back(word);
            word.clear();
            inWord = false;
        }
        else
            word += c, inWord = true;
    }
    if (inWord)
        words.push_back(word);
    return words;
}
#endif

// Runs on the CoreWindow thread once SDL has set up the app, then hands over to the engine.
static int SDLCALL uwp_entry(int argc, char *argv[])
{
    // On Xbox, UWP views are inset by the TV "safe area" unless told otherwise;
    // games draw to the whole screen and keep their HUD inside it themselves.
    try
    {
        Windows::UI::ViewManagement::ApplicationView::GetForCurrentView()->SetDesiredBoundsMode(
            Windows::UI::ViewManagement::ApplicationViewBoundsMode::UseCoreWindow);
    }
    catch (Platform::Exception ^)
    {
    }

#ifdef REDNUKEM_DEVFEEDBACK
    static std::vector<std::string> words = uwp_cmdline_words();
    if (!words.empty())
    {
        static char name[] = "rednukem";
        static std::vector<char *> args;
        if (argc < 1 || !argv)
            args.push_back(name), argc = 0;
        for (int i = 0; i < argc; ++i)
            args.push_back(argv[i]);
        for (std::string &w : words)
            args.push_back(&w[0]);
        args.push_back(nullptr);
        return SDL_main((int)args.size() - 1, args.data());
    }
#endif

    return SDL_main(argc, argv);
}

int CALLBACK WinMain(HINSTANCE, HINSTANCE, LPSTR, int)
{
    return SDL_WinRTRunApp(uwp_entry, NULL);
}
