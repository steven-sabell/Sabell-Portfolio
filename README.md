# Sabell-Portfolio
Welcome to my portfolio where I share some of my technical side projects, mainly for my Ark Survival server cluster, to include LogRaptor, Mystery Loot Pack generation, and more!

# 🦖 LogRaptor - Ark Server Log Parser & Universal Log Query Tool

LogRaptor is a powerful desktop tool originally designed for server administrators managing Ark: Survival Ascended clusters. It provides a fast, flexible way to search, filter, and analyze game server logs — helping admins identify in-game events, track player activity, and troubleshoot server behavior.

While tailored to Ark log formats, LogRaptor is structured generically enough to be adapted to any kind of line-based log files. If your logs are text-based and follow consistent patterns, LogRaptor can help you query, preview, and extract insights with ease.

🔍 Features

✅ Batch-search multiple logs across server folders

🗃️ Displays match context: server, file, and full line

🔎 Flexible keyword filtering with partial match support

🧼 Reset filters or clear searches without affecting imported data

📥 Drag-and-drop or manual folder loading

📋 Copy/export results with match counts

💡 Designed for standalone .exe deployment with splash screen and icon

📦 Originally Built For

Ark: Survival Ascended server admins (PC or Nitrado-hosted clusters)

Designed to scan logs like ShooterGame-backup, SavedArks, and others

Useful for catching:

Item transfers (TRANSFER ITEM REMOVED)

Player joins/leaves

Structure destruction

Suspicious activity across servers

🧠 Can Be Used For…

General-purpose log inspection (e.g., server logs, application logs)

Game server admins (Minecraft, Rust, Conan, etc.)

Developers debugging persistent logs

Security reviews or mod usage investigations

🚀 Getting Started

To run the tool from source:

pip install tkcalendar Pillow
python LogRaptor_Query-Tool.py


Or launch the compiled .exe (Windows only).

Note: Ensure LogRaptor_Splash_600.png and lograptor.ico are present in the executable's directory.

📁 Example File Structure
/LogRaptor_Query-Tool.py
/lograptor.ico
/LogRaptor_Splash_600.png
/README.md

⚙️ Tech Stack

tkinter – Core GUI framework

tkcalendar – For future planned date filtering

Pillow – Used to render the splash screen and image-based UI

PyInstaller – Used to create .exe distribution builds

📌 Known Issues

Clearing filters may unintentionally duplicate results in some views (being addressed)

Only one matching line per log file + line number ID may appear, even if multiple match — patch coming soon to address this

🧭 Roadmap

 Fix duplicate filter refresh bug

 Multi-match handling for same line ID

 Search presets

 Timeline visualization of events

 Server profile templates
