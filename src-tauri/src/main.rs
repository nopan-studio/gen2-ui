//! The desktop window of the theme editor. The page and all the work belong to the helper process
//! (`gen2ui editor --app`, frozen by desktop/helper.spec); docs/DESKTOP.md describes how the two talk.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::io::{BufRead, BufReader};
use std::path::{Path, PathBuf};
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::Mutex;
use std::time::Duration;

use tauri::webview::{DownloadEvent, PageLoadEvent};
use tauri::{AppHandle, Manager, RunEvent, Url, WebviewUrl, WebviewWindowBuilder, WindowEvent};
use tauri_plugin_dialog::{DialogExt, MessageDialogKind};

const WINDOW: &str = "editor";

/// The helper's process, and its stdin: dropping that is how it is asked to close.
#[derive(Default)]
struct Helper {
    process: Mutex<Option<Child>>,
    stdin: Mutex<Option<ChildStdin>>,
}

/// The file downloaded last, for the page's "Show in folder".
#[derive(Default)]
struct Saved(Mutex<Option<PathBuf>>);

type Failure = Box<dyn std::error::Error>;

/// The portable version's own folder: the one with the program, when `portable.txt` is next to it. Settings,
/// presets and builds then stay in there.
fn portable() -> Option<PathBuf> {
    let folder = std::env::current_exe().ok()?.parent()?.to_path_buf();
    folder.join("portable.txt").is_file().then_some(folder)
}

/// Start the helper and return the address it serves the editor on.
fn start(app: &AppHandle) -> Result<Url, Failure> {
    let exe = app.path().resource_dir()?.join("helper").join(format!("gen2ui-helper{}", std::env::consts::EXE_SUFFIX));
    let mut command = Command::new(&exe);
    command.args(["editor", "--app"]).stdin(Stdio::piped()).stdout(Stdio::piped());
    if let Some(folder) = portable() {
        command.arg("--out").arg(folder.join("output")).arg("--presets").arg(folder.join("data").join("presets"));
    } else {
        let home = app.path().document_dir().or_else(|_| app.path().home_dir())?;
        command.arg("--out").arg(home.join("Gen2 UI"));
    }
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        command.creation_flags(0x0800_0000); // CREATE_NO_WINDOW; the programs it starts share its hidden console
    }
    let mut child = command.spawn().map_err(|e| format!("{}: {e}", exe.display()))?;
    let stdout = child.stdout.take().ok_or("no output")?;
    let helper = app.state::<Helper>();
    *helper.stdin.lock().unwrap() = child.stdin.take();
    *helper.process.lock().unwrap() = Some(child);

    let mut line = String::new();
    BufReader::new(stdout).read_line(&mut line)?;
    let hello: serde_json::Value = serde_json::from_str(&line).map_err(|_| "The editor's helper stopped while starting.")?;
    Ok(hello["url"].as_str().ok_or("The editor's helper gave no address.")?.parse()?)
}

/// Open the file's folder with the file selected.
fn show_in_folder(file: &Path) {
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        let _ = Command::new("explorer.exe").raw_arg(format!("/select,\"{}\"", file.display())).spawn();
    }
    #[cfg(not(windows))]
    let _ = file;
}

fn open(app: &AppHandle) -> Result<(), Failure> {
    let url = start(app)?;
    let (home, shown) = (url.origin(), app.clone());
    let mut window = WebviewWindowBuilder::new(app, WINDOW, WebviewUrl::External(url))
        .title("Gen2 UI")
        .inner_size(1360.0, 860.0)
        .min_inner_size(720.0, 520.0)
        .center()
        .visible(false) // until the page is there: the first load takes a second or two
        .on_page_load(|window, load| {
            if load.event() == PageLoadEvent::Finished {
                let _ = window.show();
            }
        })
        .disable_drag_drop_handler() // the page handles its own dragging
        .on_download(|page, event| {
            // The window shows nothing of a download by itself, so the page tells where the file is.
            if let DownloadEvent::Finished { path, success, .. } = event {
                let file = path.as_ref().map(|p| p.display().to_string());
                *page.state::<Saved>().0.lock().unwrap() = path;
                let _ = page.eval(format!("downloaded({}, {success})", serde_json::json!(file)));
            }
            true
        })
        .on_navigation(move |to| {
            if to.as_str() == "gen2ui:show" {
                if let Some(file) = shown.state::<Saved>().0.lock().unwrap().as_deref() {
                    show_in_folder(file); // only ever the last download, whatever the page asks for
                }
                return false;
            }
            to.scheme() == "blob" || to.origin() == home // blob: theme file downloads
        });
    if let Some(folder) = portable() {
        window = window.data_directory(folder.join("data").join("window"));
    }
    window.build()?;
    Ok(())
}

/// Ask the helper to close and wait until it has. A build stops at once; an installation is finished first,
/// with the window still showing its progress. Killing the helper could leave the console without a file.
fn close(app: AppHandle) {
    let helper = app.state::<Helper>();
    if helper.stdin.lock().unwrap().take().is_none() {
        return; // already closing
    }
    std::thread::spawn(move || {
        let helper = app.state::<Helper>();
        let mut tries = 0;
        while let Some(Ok(None)) = helper.process.lock().unwrap().as_mut().map(Child::try_wait) {
            tries += 1;
            if tries == 20 {
                if let Some(w) = app.get_webview_window(WINDOW) {
                    let _ = w.set_title("Gen2 UI: finishing the installation, keep the console connected");
                }
            }
            std::thread::sleep(Duration::from_millis(50));
        }
        app.exit(0);
    });
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _, _| {
            if let Some(w) = app.get_webview_window(WINDOW) {
                let _ = w.unminimize();
                let _ = w.set_focus();
            }
        }))
        .plugin(tauri_plugin_dialog::init())
        .manage(Helper::default())
        .manage(Saved::default())
        .setup(|app| {
            let app = app.handle().clone();
            std::thread::spawn(move || {
                if let Err(e) = open(&app) {
                    app.dialog().message(e.to_string()).title("Gen2 UI could not start").kind(MessageDialogKind::Error).blocking_show();
                    app.exit(1);
                }
            });
            Ok(())
        })
        .on_window_event(|window, event| {
            if let WindowEvent::CloseRequested { api, .. } = event {
                api.prevent_close();
                close(window.app_handle().clone());
            }
        })
        .build(tauri::generate_context!())
        .expect("the Tauri configuration is valid")
        .run(|_, event| {
            // No window exists while the helper starts: only an explicit exit (with a code) ends the app.
            if let RunEvent::ExitRequested { code: None, api, .. } = event {
                api.prevent_exit();
            }
        });
}
