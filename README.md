# BP Snippet Vault

**BP Snippet Vault** is a lightweight desktop utility for **storing, organizing, and visualizing Unreal Engine Blueprint snippets** outside the Unreal Editor.

It allows you to copy Blueprint nodes from Unreal Engine, save them as reusable snippets, attach screenshots, add notes, and visualize their structure — all in a clean, resizable UI.

---

## ✨ Why BP Snippet Vault?

Unreal Engine supports copy & paste for Blueprint nodes, but:

- There’s no built-in way to **store snippets long-term**
- No easy way to **organize reusable Blueprint logic**
- No visual reference once you paste text somewhere else

BP Snippet Vault solves this by acting as an **external Blueprint memory bank**.

---

## 🚀 Features

### 📌 Blueprint Snippet Storage

- Save Blueprint nodes directly from the clipboard (Ctrl+C → Save from Clipboard)
- Snippets are stored in a **user-selected folder**
- No hidden app data — everything is file-based and transparent

### 🗂 Metadata & Notes

Each snippet supports:

- Name
- Category
- Tags
- Notes
- Engine version (optional)

## 📸 Screenshots

### Main Window

<img title="" src="bp_snippet_vault_scn.png" alt="Main Window" width="750">

### Files Saved as

<img title="" src="scn2.png" alt="Main Window" width="750">

Using the name provided  during creation.

### 🖼 Screenshot Support

- Attach Blueprint screenshots for visual reference
- Screenshots are stored alongside snippet files

### 📊 Blueprint Analysis & Visualization

BP Snippet Vault can analyze Blueprint clipboard text and provide:

#### 🔹 Summary View

- Node count
- Node type breakdown
- Useful structural info

#### 🔹 Flow View (Text-Based)

- High-level logical flow of how nodes connect
- Easy to understand without opening Unreal

#### 🔹 Graph View

- Auto-generated node graph preview
- Nodes rendered as boxes
- Connections drawn between nodes
- Pan / zoom support

### 🧩 Modular, Resizable UI

- All major sections are separated by **visible splitters**
- Resize panels freely for better inspection
- Designed for large and complex snippets

### 🔁 Reuse Anywhere

- Copy any saved snippet back to the clipboard
- Paste directly into Unreal Engine Blueprint editor

---

## 📂 Storage Format

Each snippet is stored in its own folder:

SnippetLibrary/
└─ MySnippet/
├─ snippet.json # Metadata & notes
├─ snippet.txt # Raw Blueprint clipboard text
└─ screenshot.png # Optional screenshot

This makes snippets:

- Easy to back up
- Easy to version-control
- Easy to share

---

## 🛠 How to Use

### 1️⃣ Select a Snippet Library Folder

Click **Open Folder…** and choose where snippets should be saved.

### 2️⃣ Save a Blueprint Snippet

1. Select Blueprint nodes in Unreal Engine  
2. Press **Ctrl + C**  
3. Open BP Snippet Vault  
4. Click **Save from Clipboard**  
5. Enter name, category, and tags  

### 3️⃣ View & Edit

Select a snippet to:

- Read notes
- View screenshots
- Inspect flow and graph visualizations
- Edit metadata and save changes

### 4️⃣ Reuse in Unreal

Select a snippet → **Copy to Clipboard** → paste in Unreal with **Ctrl + V**.

## ⚠ Limitations

- Graph visualization is **best-effort**, not a full Blueprint editor
- Node layout does not match Unreal’s exact graph layout
- Designed for **logic reference and reuse**, not direct editing

For Unreal Engine developers who hate re-writing the same Blueprint logic.