================================================================================
                        CSV REPORT DASHBOARD v3.0
                     Ocean Carrier Report Analysis Tool
================================================================================

OVERVIEW
--------
CSV Report Dashboard is a desktop application for uploading, viewing, and 
analyzing ocean carrier CSV reports. It helps you track inventory changes 
between report versions and quickly identify new items, removed items, and 
FRL (Freight Release) status changes.


================================================================================
                              GETTING STARTED
================================================================================

1. LAUNCHING THE APP
   - Double-click "CSVDashboard_v3.exe" in the dist folder
   - The app will open with the main dashboard view

2. UPLOADING YOUR FIRST CSV
   - Click the "Upload CSV" button in the top-left
   - Select your ocean carrier report CSV file
   - The file must contain these required columns:
     CONTAINER, SEAL #, CARRIER, MBL, MI, VESSEL, HB, OUTER QUANTITY, 
     PCS, WT_LBS, CNEE, FRL, FILE_NO, DEST, VOLUME, VBOND#, TDF

3. VIEWING DATA
   - After upload, your data appears in the main table
   - Click column headers to sort by that column
   - Use the search bar to find specific items


================================================================================
                              MAIN FEATURES
================================================================================

METRIC BUTTONS (Top Row)
------------------------
Click any button to filter the displayed data:

  [Total Rows]      - Shows all items in the current upload
  [Items WITH FRL]  - Shows only items that have an FRL date
  [Items WITHOUT FRL] - Shows only items missing an FRL date
  [NEW Items]       - Shows items that are NEW compared to previous upload
  [Removed Items]   - Shows items that were REMOVED from previous upload
  [Newly FRL'd]     - Shows items that just received FRL dates

* The active filter is highlighted in BLUE
* Click "Clear Filter" to return to viewing all items


SEARCH FEATURE
--------------
Located above the data table:

  1. Select a field from the dropdown (All Fields, HB, MBL, CONTAINER, etc.)
  2. Type your search term in the text box
  3. Results filter in real-time as you type
  4. Click "Clear" to reset the search


UPLOAD MANAGEMENT (Left Panel)
------------------------------
  - Upload History: Shows all your uploaded CSV files (newest first)
  - Star (⭐) indicates the most recent upload
  - Click any upload to view its data

  Bottom Buttons:
  [Open Folder] - Opens the uploads folder in Windows Explorer
  [Delete]      - Removes the selected upload from the database
  [Refresh]     - Reloads the upload list


DOWNLOAD DATA
-------------
  - Click "Download as CSV" to export the currently displayed data
  - Works with any filter or search applied
  - Saves to a location of your choice


================================================================================
                           HOW COMPARISONS WORK
================================================================================

When you upload a new CSV file, the app automatically compares it to your 
previous upload using the HB (House Bill) field:

NEW Items:
  Items with HB values that exist in the NEW upload but NOT in the previous one.
  Example: You had 100 items, now you have 103 with 3 new HBs = 3 NEW Items

Removed Items:
  Items with HB values that existed in the PREVIOUS upload but NOT in the new one.
  Example: You had 100 items, now you have 97 (3 HBs are gone) = 3 Removed Items

Newly FRL'd:
  Items that had NO FRL date in the previous upload but NOW have an FRL date.
  This helps track which shipments just received freight release.


================================================================================
                              DATA STORAGE
================================================================================

  - All data is stored in: data/reports.db (SQLite database)
  - Uploaded CSV files are copied to: uploads/ folder
  - To start fresh, delete the data/reports.db file


================================================================================
                              TIPS & TRICKS
================================================================================

  ✓ Upload reports in chronological order for accurate comparisons
  ✓ Use the search to quickly find specific HB or MBL numbers
  ✓ Export filtered views to share specific data with colleagues
  ✓ Delete old uploads periodically to keep the database lean
  ✓ The app normalizes HB numbers automatically (handles scientific notation)


================================================================================
                            KEYBOARD SHORTCUTS
================================================================================

  Ctrl+O  - Open/Upload new CSV file (via File menu)
  Ctrl+Q  - Exit application


================================================================================
                              TROUBLESHOOTING
================================================================================

Problem: "Missing required columns" error
Solution: Ensure your CSV has all 17 required columns listed above

Problem: Data shows incorrect NEW/Removed counts
Solution: Delete existing uploads and re-upload in correct order

Problem: App won't start
Solution: Make sure you're running from the dist folder where the .exe is located


================================================================================
                                VERSION INFO
================================================================================

Version: 3.0
Built with: Python 3.14, PyQt6
Database: SQLite

© 2024 Global CFS, Inc.

================================================================================
