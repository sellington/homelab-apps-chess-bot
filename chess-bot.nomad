job "chess-bot" {
  datacenters = ["homelab"]
  type        = "service"

  group "chess-bot" {
    count = 1

    network {
      port "http" {
        static = 5201
      }
    }

    task "server" {
      driver = "docker"

      config {
        image = "localhost:5001/chess-bot:latest"
        ports = ["http"]
        force_pull = true
      }

      service {
        name = "chess-bot"
        port = "http"
        tags = [
          "traefik.enable=true",
          "traefik.http.routers.chess-bot.rule=Host(`chess.lab.sellingtron.com`)",
        ]
        check {
          type     = "http"
          path     = "/status"
          interval = "60s"
          timeout  = "15s"
        }
      }

      env {
        RPI_AGENT_URL = "http://10.1.1.203:5000"
        RPI_STREAM_URL = "http://10.1.1.203:8080/stream"
      }

      resources {
        cpu    = 500
        memory = 512
      }
    }
  }
}
