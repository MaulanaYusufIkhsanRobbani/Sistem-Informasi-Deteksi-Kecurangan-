import base64
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding
import os


class CryptoCipher:
    list_user = [
        "P93853",
        "P93233",
        "P93672",
        "P93288",
        "P93734",
        "INNCONJK194",
        "P92246",
        "Adli"
    ]
    list_password = [
        0x776f6c6f776f6c6f6b757761746f,
        0x4c745f30335f6b656e617269,
        0x476164616931323321,
        0x476164616933323121,
        0x53756b6162616e67657421393234,
        0x6f6d6e756765,
        0x404e696e756b323630383932,
        0x70617373776f72645f626172755f73617961
    ]  # tambahkan pass word hex disini

    list_key = [
        0x215e7529406a21394b6c323c612f3a58,
        0x215e7529406a21394b6c323c612f3a58,
        0x215e7529406a21394b6c323c612f3a58,
        0x215e7529406a21394b6c323c612f3a58,
        0x215e7529406a21394b6c323c612f3a58,
        0x215e7529406a21394b6c323c612f3a58,
        0x215e7529406a21394b6c323c612f3a58,
        0x215e7529406a21394b6c323c612f3a58
    ]


    is_authorized = False
    is_valid_key = False
    user_key = ""
    user_password = ""

    def __init__(self, user, password):
        key = 121
        _key = (2 * 3 + 5) ** 2

        if _key == key:
            self.is_valid_key = True
            try:
                index_user = self.list_user.index(user)
                user_password = self.list_password[index_user]
            except ValueError:
                index_user = 999

            if index_user == 999:
                self.is_authorized = False
            else:
                self.user_password = str(bytes.fromhex(hex(user_password)[2:]).decode('utf-8'))
                if self.user_password == password:
                    self.user_key = str(bytes.fromhex(hex(self.list_key[index_user])[2:]).decode('utf-8'))
                    self.is_authorized = True
                    self.key = bytes(self.user_key, 'utf-8')
                else:
                    self.is_authorized = False
        else:
            self.is_valid_key = False

    def encrypt(self, raw):
        if not self.is_authorized or not self.is_valid_key:
            return "Unauthorized"
        if raw is None:
            raw = "Unknown"
        if len(str(raw)) == 0:
            raw = "Unknown"

        iv = os.urandom(16)
        padder = padding.PKCS7(algorithms.AES.block_size).padder()
        raw_padded = padder.update(raw.encode('utf-8')) + padder.finalize()

        cipher = Cipher(algorithms.AES(self.key), modes.CFB(iv), backend=default_backend())
        encryptor = cipher.encryptor()
        encrypted = encryptor.update(raw_padded) + encryptor.finalize()

        return base64.b64encode(iv + encrypted).decode('utf-8')

    def decrypt(self, enc):
        if not self.is_authorized or not self.is_valid_key:
            return "Unauthorized"

        enc = base64.b64decode(enc)
        iv = enc[:16]
        encrypted_message = enc[16:]

        cipher = Cipher(algorithms.AES(self.key), modes.CFB(iv), backend=default_backend())
        decryptor = cipher.decryptor()
        decrypted_padded = decryptor.update(encrypted_message) + decryptor.finalize()

        unpadder = padding.PKCS7(algorithms.AES.block_size).unpadder()
        decrypted = unpadder.update(decrypted_padded) + unpadder.finalize()

        return decrypted.decode('utf-8')

