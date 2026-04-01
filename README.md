# Video Downloader — M3U8 / HLS

Aplicação web para download de vídeos em formato M3U8/HLS com barra de progresso em tempo real via WebSocket e download direto pelo navegador.

---

## Funcionalidades

- Download de múltiplos vídeos simultaneamente (um por linha)
- Barra de progresso em tempo real por vídeo (WebSocket)
- Botão para baixar o arquivo direto no navegador após a conclusão
- Suporte a URLs com wrapper `videohls.php`
- Download via **FFmpeg** (método principal) com fallback para **yt-dlp**
- Nomenclatura automática e sequencial sem sobrescrever arquivos existentes

---

## Pré-requisitos

- Python 3.10+
- FFmpeg instalado no sistema

```bash
sudo apt install ffmpeg
```

---

## Instalação

```bash
git clone https://github.com/seu-usuario/video-downloader.git
cd video-downloader
pip install -r requirements.txt
```

---

## Como usar

**Iniciar o servidor:**

```bash
python3 app.py
```

Acesse no navegador: [http://localhost:5000](http://localhost:5000)

**Iniciar em background:**

```bash
nohup python3 app.py > vd.log 2>&1 &
```

**Parar o servidor:**

```bash
pkill -f "python3 app.py"
```

---

## Como funciona

1. Cole os links dos vídeos (um por linha) na área de texto
2. Clique em **Baixar**
3. Acompanhe o progresso de cada vídeo em tempo real
4. Ao concluir, clique em **Baixar arquivo** para salvar no seu computador

Os arquivos ficam salvos localmente na pasta `downloads/` com nomes sequenciais (`episodio_1.mp4`, `episodio_2.mp4`, ...).

---

## Stack

| Camada    | Tecnologia                        |
|-----------|-----------------------------------|
| Backend   | Python 3 + Flask + Flask-SocketIO |
| Download  | FFmpeg / yt-dlp                   |
| Frontend  | HTML5 + Bootstrap 5 + Socket.IO   |

---

## Estrutura do projeto

```
video-downloader/
├── app.py               # Servidor Flask + lógica de download
├── requirements.txt     # Dependências Python
├── templates/
│   └── index.html       # Interface web
└── downloads/           # Vídeos baixados (gerado automaticamente)
```

---

## Endpoints

| Método | Rota               | Descrição                              |
|--------|--------------------|----------------------------------------|
| GET    | `/`                | Interface web                          |
| POST   | `/download`        | Inicia downloads em background         |
| GET    | `/files`           | Lista arquivos baixados (JSON)         |
| GET    | `/files/<arquivo>` | Faz download do arquivo no navegador   |

---

## Dependências

```
flask
flask-socketio
yt-dlp
```

---

## Licença

MIT
