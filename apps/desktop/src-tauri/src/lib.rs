use tauri::{menu::{MenuBuilder, MenuItemBuilder}, tray::TrayIconBuilder, Emitter, Manager};
use tauri_plugin_global_shortcut::{Code, GlobalShortcutExt, Shortcut, ShortcutState};
use std::sync::Mutex;
use std::time::Duration;

const PTT_EVENT: &str = "airi-ptt-toggle";
const LEGACY_PTT_EVENT: &str = "airi://ptt-toggle";
const VISIBILITY_EVENT: &str = "airi-window-visibility";

#[derive(Default)]
struct UserWindowVisibilityState {
    hidden_by_tray: Mutex<bool>,
}

pub fn run() {
    tauri::Builder::default()
        .manage(UserWindowVisibilityState::default())
        .plugin(tauri_plugin_shell::init())
        .plugin(
            tauri_plugin_global_shortcut::Builder::new()
                .with_handler(|app, shortcut, event| {
                    println!("Airi global shortcut received: {:?} state={:?}", shortcut, event.state());
                    if event.state() == ShortcutState::Pressed {
                        println!("Airi global hotkey pressed: {:?}", shortcut);
                        let shortcut_debug = format!("{shortcut:?}");
                        let key = if shortcut_debug.contains("ScrollLock") {
                            "ScrollLock"
                        } else if shortcut_debug.contains("Pause") {
                            "Pause"
                        } else if shortcut_debug.contains("F13") {
                            "F13"
                        } else {
                            "Unknown"
                        };
                        let (raw_window_visible, raw_window_minimized) = app
                            .get_webview_window("main")
                            .map(|window| (
                                window.is_visible().unwrap_or(false),
                                window.is_minimized().unwrap_or(false),
                            ))
                            .unwrap_or((false, false));
                        let hidden_by_tray = app
                            .state::<UserWindowVisibilityState>()
                            .hidden_by_tray
                            .lock()
                            .map(|hidden| *hidden)
                            .unwrap_or(true);
                        let window_visible = raw_window_visible && !raw_window_minimized && !hidden_by_tray;
                        println!("Airi main window raw visible at hotkey: {raw_window_visible}");
                        println!("Airi main window minimized at hotkey: {raw_window_minimized}");
                        println!("Airi hidden by tray at hotkey: {hidden_by_tray}");
                        println!("Airi effective window visible at hotkey: {window_visible}");
                        let payload = serde_json::json!({
                            "source": "global_hotkey",
                            "key": key,
                            "windowVisible": window_visible,
                            "rawWindowVisible": raw_window_visible,
                            "rawWindowMinimized": raw_window_minimized,
                            "hiddenByTray": hidden_by_tray,
                        });
                        let mut emitted_to_window = false;
                        if let Some(window) = app.get_webview_window("main") {
                            match window.emit(PTT_EVENT, payload.clone()) {
                                Ok(()) => {
                                    emitted_to_window = true;
                                    println!("Emitted airi-ptt-toggle to main window");
                                }
                                Err(error) => println!("Failed to emit airi-ptt-toggle to main window: {error}"),
                            }
                        } else {
                            println!("Main window not found for airi-ptt-toggle");
                        }
                        if !emitted_to_window {
                            let _ = app.emit(PTT_EVENT, payload.clone());
                        }
                        let _ = app.emit(LEGACY_PTT_EVENT, payload);
                    } else if event.state() == ShortcutState::Released {
                        println!("Airi global hotkey released: {:?}", shortcut);
                    }
                })
                .build(),
        )
        .setup(|app| {
            let show = MenuItemBuilder::with_id("show", "Mostrar Airi").build(app)?;
            let hide = MenuItemBuilder::with_id("hide", "Ocultar Airi").build(app)?;
            let quit = MenuItemBuilder::with_id("quit", "Salir").build(app)?;
            let menu = MenuBuilder::new(app).items(&[&show, &hide, &quit]).build()?;
            TrayIconBuilder::new()
                .menu(&menu)
                .tooltip("Airi")
                .on_menu_event(|app, event| {
                    if event.id() == "quit" {
                        app.exit(0);
                    } else if let Some(window) = app.get_webview_window("main") {
                        if event.id() == "show" {
                            if let Ok(mut hidden) = app.state::<UserWindowVisibilityState>().hidden_by_tray.lock() {
                                *hidden = false;
                            }
                            println!("Airi tray show: hidden_by_tray=false");
                            let _ = window.show();
                            let _ = window.unminimize();
                            let _ = window.emit(VISIBILITY_EVENT, serde_json::json!({
                                "visible": true,
                                "reason": "tray_show",
                            }));
                        } else if event.id() == "hide" {
                            if let Ok(mut hidden) = app.state::<UserWindowVisibilityState>().hidden_by_tray.lock() {
                                *hidden = true;
                            }
                            println!("Airi tray hide: hidden_by_tray=true");
                            let _ = window.hide();
                            let _ = window.emit(VISIBILITY_EVENT, serde_json::json!({
                                "visible": false,
                                "reason": "tray_hide",
                            }));
                        }
                    }
                })
                .build(app)?;

            let candidates = [
                ("Scroll Lock", Shortcut::new(None, Code::ScrollLock)),
                ("Pause", Shortcut::new(None, Code::Pause)),
                ("F13", Shortcut::new(None, Code::F13)),
            ];
            let mut active_hotkey = "Unavailable";
            for (label, shortcut) in candidates {
                match app.global_shortcut().register(shortcut) {
                    Ok(()) => {
                        println!("Airi global hotkey registered: {label}");
                        if active_hotkey == "Unavailable" {
                            active_hotkey = label;
                        }
                    }
                    Err(error) => println!("Airi global hotkey unavailable: {label} ({error})"),
                }
            }
            println!("Airi active hotkey: {active_hotkey}");
            let handle = app.handle().clone();
            let configured_hotkey = active_hotkey.to_string();
            std::thread::spawn(move || {
                std::thread::sleep(Duration::from_millis(500));
                let _ = handle.emit("airi-hotkey-config", configured_hotkey.clone());
                let _ = handle.emit("airi://hotkey-config", configured_hotkey);
            });
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running Airi desktop");
}
