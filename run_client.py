import argparse

from gui.app import QueueGUI
from network.client import QueueClient


def main():

    parser = argparse.ArgumentParser(
        description="AntriKampus Client Application"
    )

    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Alamat IP server"
    )

    parser.add_argument(
        "--port",
        type=int,
        default=5050,
        help="Port server"
    )

    parser.add_argument(
        "--timeout",
        type=float,
        default=5.0,
        help="Batas waktu komunikasi dalam detik"
    )

    parser.add_argument(
        "--preview",
        action="store_true",
        help="Menjalankan GUI tanpa socket client"
    )

    args = parser.parse_args()

    if not 1 <= args.port <= 65535:
        parser.error("Port harus berada antara 1 dan 65535.")

    if args.timeout <= 0:
        parser.error("Timeout harus lebih besar dari 0.")

    if args.preview:

        client = None

    else:

        from network.client import QueueClient

        client = QueueClient(
            host=args.host,
            port=args.port,
            timeout=args.timeout
        )

    app = QueueGUI(client=client)

    if args.preview:
        app.connection_text.set(
            "Mode preview - tanpa server"
        )

    app.mainloop()


if __name__ == "__main__":
    main()