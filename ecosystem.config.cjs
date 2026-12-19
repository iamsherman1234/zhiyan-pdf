module.exports = {
  apps: [
    {
      name: "zhiyan-pdf",
      cwd: "/home/ubuntu/apps/tools/zhiyan-pdf",
      script: "/home/ubuntu/apps/tools/zhiyan-pdf/.venv/bin/python",
      args: "server.py --host 0.0.0.0 --port 8765",
      interpreter: "none",
      exec_mode: "fork",
      instances: 1,
      autorestart: true,
      watch: false,
      restart_delay: 3000,
      max_memory_restart: "600M",
      env: {
        PYTHONUNBUFFERED: "1",
        HOST: "0.0.0.0",
        PORT: "8765"
      }
    }
  ]
};
