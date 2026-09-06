import os

from app import create_app

app = create_app()


if __name__ == "__main__":
    # Port i host ze srodowiska; 5004 to wartosc stala z rejestru appctl.
    # Wczesniej 5002 bylo zaszyte w kodzie i kolidowalo z mediageneratorem,
    # a host 0.0.0.0 wystawial aplikacje deweloperska na siec.
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "5004"))
    app.run(host=host, debug=True, port=port)
