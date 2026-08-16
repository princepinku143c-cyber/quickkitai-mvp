module.exports = {
  apps: [
    {
      name: 'dashboard-full',
      script: '/opt/data/quickkitai_mvp/run_dashboard.py',
      interpreter: '/opt/data/quickkitai_mvp/.venv/bin/python',
      cwd: '/opt/data/quickkitai_mvp',
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '512M',
      env: {
        PYTHONPATH: '/opt/data/quickkitai_mvp',
        PATH: '/opt/data/quickkitai_mvp/.venv/bin:/usr/bin:/bin'
      }
    },
    {
      name: 'dashboard-react',
      script: 'npx',
      args: 'serve -s dashboard-react-deploy -l 8080',
      cwd: '/opt/data/quickkitai_mvp',
      instances: 1,
      autorestart: true,
      watch: false
    },
    {
      name: 'qkai-tunnel',
      script: '/opt/data/profiles/swarm/.cloudflared/cloudflared',
      args: 'tunnel --config /opt/data/quickkitai_mvp/cloudflared/config.yml run',
      cwd: '/opt/data/quickkitai_mvp',
      instances: 1,
      autorestart: true,
      watch: false
    },
    {
      name: 'hermes-gateway',
      script: '/opt/hermes/.venv/bin/hermes',
      args: 'gateway run',
      interpreter: '/opt/hermes/.venv/bin/python3',
      cwd: '/opt/hermes',
      instances: 1,
      autorestart: true,
      watch: false,
      max_restarts: 20,
      restart_delay: 3000,
      max_memory_restart: '1G',
      env: {
        HERMES_HOME: '/opt/data/profiles/swarm',
        PATH: '/opt/hermes/.venv/bin:/usr/bin:/bin',
        PYTHONPATH: '/opt/hermes'
      }
    }
  ]
};
