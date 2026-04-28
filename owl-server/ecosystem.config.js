#!/bin/bash
# Owl Fund NAV System - PM2 生态配置

module.exports = {
  apps: [
    {
      name: "owl-server",
      script: "uvicorn",
      args: "main:app --host 0.0.0.0 --port 8000 --workers 4",
      cwd: "./",
      env: {
        PYTHONPATH: ".",
      },
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: "1G",
      log_date_format: "YYYY-MM-DD HH:mm:ss",
      error_file: "./logs/error.log",
      out_file: "./logs/out.log",
      merge_logs: true,
    },
  ],
};
