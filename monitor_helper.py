{
  "dry_run": true,
  "step_mode": true,
  "countdown_seconds": 10,
  "source_window_keywords": [
    "Bestellung anlegen"
  ],
  "target_window_keywords": [
    "Einzelplanung",
    "mehrstufig"
  ],
  "same_window_tabs": false,
  "positions": [
    10,
    20,
    30,
    40,
    50
  ],
  "start_position": 10,
  "position_step": 10,
  "max_position": 200,
  "max_items": 20,
  "auto_read": false,
  "material_regex": "^\\d{5,18}$",
  "read_retries": 2,
  "consecutive_missing_limit": 2,
  "enter_count": 3,
  "enter_waits": [
    1.5,
    2.0,
    4.0
  ],
  "page_timeout": 15.0,
  "stable_seconds": 1.0,
  "click_pre_delay": 0.5,
  "item_delay": 1.0,
  "template_matching": true,
  "template_threshold": 0.88,
  "ocr_enabled": false,
  "ocr_min_confidence": 85.0,
  "tesseract_cmd": "",
  "logs_path": "logs",
  "screenshots_path": "logs/screenshots",
  "results_csv": "logs/results.csv",
  "coordinates": {
    "position10": [
      200,
      400
    ],
    "material10": [
      350,
      400
    ],
    "position20": [
      200,
      430
    ],
    "target_material": [
      420,
      260
    ],
    "back_button": [
      35,
      55
    ],
    "source_tab": [
      200,
      80
    ],
    "target_tab": [
      420,
      80
    ]
  },
  "calibration": {
    "row_height": 30,
    "timestamp": "未校准",
    "source_window_rect": [],
    "target_window_rect": [],
    "source_monitor_index": null,
    "monitor_layout": [],
    "dpi_awareness": "未校准",
    "user_confirmed": false
  },
  "back_search_region": [
    0,
    0,
    300,
    140
  ],
  "source_cell_capture_size": [
    160,
    32
  ],
  "scroll_amount": -5,
  "max_scroll_attempts": 8,
  "require_layout_match": true,
  "move_only_in_dry_run": true
}