import socket
import json


class QueueClientError(Exception):
    pass


class ClientConnectionError(QueueClientError):
    pass


class ClientProtocolError(QueueClientError):
    pass

class QueueClient:

    MAX_REQUEST_BYTES = 4096
    MAX_RESPONSE_BYTES = 1024 * 1024

    def __init__(
        self,
        host="127.0.0.1",
        port=5050,
        timeout=5.0
    ):

        self.host = host
        self.port = port
        self.timeout = timeout


    def encode_request(self, request):

        if not isinstance(request, dict):

            raise ClientProtocolError(
                "Request harus berupa dictionary."
            )

        if not isinstance(request.get("cmd"), str):

            raise ClientProtocolError(
                "Field cmd harus berupa string."
            )

        try:

            data = json.dumps(
                request,
                ensure_ascii=False,
                allow_nan=False
            ).encode("utf-8")

        except (TypeError, ValueError, UnicodeError) as error:

            raise ClientProtocolError(
                "Request tidak dapat diubah menjadi JSON."
            ) from error

        if len(data) > self.MAX_REQUEST_BYTES:

            raise ClientProtocolError(
                "Ukuran request melebihi 4096 byte."
            )

        return data + b"\n"


    def receive_response(self, connection):

        buffer = bytearray()

        while True:

            chunk = connection.recv(4096)

            if not chunk:

                raise ClientProtocolError(
                    "Koneksi ditutup sebelum response lengkap."
                )

            buffer.extend(chunk)

            newline_index = buffer.find(b"\n")

            if newline_index != -1:

                if newline_index > self.MAX_RESPONSE_BYTES:

                    raise ClientProtocolError(
                        "Ukuran response terlalu besar."
                    )

                line = bytes(buffer[:newline_index])

                break

            if len(buffer) > self.MAX_RESPONSE_BYTES:

                raise ClientProtocolError(
                    "Ukuran response terlalu besar."
                )

        try:

            response = json.loads(
                line.decode("utf-8")
            )

        except (
            UnicodeDecodeError,
            json.JSONDecodeError
        ) as error:

            raise ClientProtocolError(
                "Response bukan JSON UTF-8 yang valid."
            ) from error

        if not isinstance(response, dict):

            raise ClientProtocolError(
                "Response harus berupa objek JSON."
            )

        if type(response.get("ok")) is not bool:

            raise ClientProtocolError(
                "Field ok harus berupa boolean."
            )

        return response


    def send_request(self, request):

        data = self.encode_request(request)

        try:

            with socket.create_connection(
                (self.host, self.port),
                timeout=self.timeout
            ) as connection:

                connection.sendall(data)

                return self.receive_response(
                    connection
                )

        except socket.timeout as error:

            raise ClientConnectionError(
                "Server melebihi batas waktu komunikasi."
            ) from error

        except OSError as error:

            raise ClientConnectionError(
                "Koneksi ke server gagal."
            ) from error