from os import access
import psycopg2
import smtplib
import http.client
import json
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from psycopg2.extras import RealDictCursor
from datetime import datetime
from dotenv import load_dotenv
import logging
import requests
import html

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

username_ext = os.environ.get("username_ext")
password_ext = os.environ.get("password_ext")
url = os.environ.get("url")              
source = os.environ.get("source")        
email_from = os.environ.get("email_from")
username_email = os.environ.get("username_email")


DB_CONFIG = {
    "dbname": os.getenv("PG_DATABASE"),
    "user": os.getenv("PG_USER"),
    "password": os.getenv("PG_PASSWORD"),
    "host": os.getenv("PG_HOST"),
    "port": os.getenv("PG_PORT"),
}

APP_URL = "https://fraud_detection_system.co.id"

DIVISI_KANWIL_SQL = """
    case
        when l.div_name = 'Kantor Wilayah I' then 'Kanwil Medan'
        when l.div_name = 'Kantor Wilayah II' then 'Kanwil Pekanbaru'
        when l.div_name = 'Kantor Wilayah III' then 'Kanwil Palembang'
        when l.div_name = 'Kantor Wilayah IV' then 'Kanwil Balikpapan'
        when l.div_name = 'Kantor Wilayah V' then 'Kanwil Manado'
        when l.div_name = 'Kantor Wilayah VI' then 'Kanwil Makassar'
        when l.div_name = 'Kantor Wilayah VII' then 'Kanwil Denpasar'
        when l.div_name = 'Kantor Wilayah VIII' then 'Kanwil Jakarta1'
        when l.div_name = 'Kantor Wilayah IX' then 'Kanwil Jakarta2'
        when l.div_name = 'Kantor Wilayah X' then 'Kanwil Bandung'
        when l.div_name = 'Kantor Wilayah XI' then 'Kanwil Semarang'
        when l.div_name = 'Kantor Wilayah XII' then 'Kanwil Surabaya'
        else l.div_name
    end
"""
 
def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)


def get_unsent_list(cursor):
    """Step 1: list antrian yang belum dikirim emailnya."""
    cursor.execute(
        """
        SELECT distinct case_id, assignee
        FROM dm_tbl_sidik_batch_email
        WHERE is_sent = false
          AND assignee IS NOT NULL
        """
    )
    return cursor.fetchall()


def get_assignee_list(unsent_list):
    return sorted({row["assignee"] for row in unsent_list})


def count_case_per_assignee(unsent_list, assignee):
    rows = [row for row in unsent_list if row["assignee"] == assignee]
    jumlah_case = len({row["case_id"] for row in rows})
    ids = [row["case_id"] for row in rows]
    return jumlah_case, ids


def get_recipients(cursor, assignee):
    query = f"""
        SELECT DISTINCT u.nik, l.nama, l.prim_email AS email
        FROM user_mngt u
        JOIN dm_tbl_sidik_list_pegawai l ON u.nik = l.nik_pendek
        WHERE lower({DIVISI_KANWIL_SQL}) = lower(%s)
          AND l.prim_email IS NOT NULL
    """
    cursor.execute(query, (assignee,))
    return cursor.fetchall()


def mark_as_sent(conn, assignee):
    with conn.cursor() as cursor:
        cursor.execute(
            """
            UPDATE dm_tbl_sidik_batch_email
            SET is_sent = true, sent_at = CURRENT_TIMESTAMP
            WHERE assignee = %s
            """,
            (assignee,),
        )
        updated = cursor.rowcount
    conn.commit()
    return updated

def get_token():
    try:
        response = requests.post(
            url,
            auth=(username_ext, password_ext),
            data={"grant_type": "client_credentials"},
            timeout=30,
        )
        response.raise_for_status()
        return response.json()["data"]["access_token"]
    except requests.exceptions.RequestException as e:
        logger.error(f"Gagal mengambil token: {e}")
        if e.response is not None:
            logger.error(f"Detail error: {e.response.text}")
        return None


def generate_html_body(assignee, jumlah_case):
    hari_ini = datetime.now().strftime("%d %B %Y")
    assignee_esc = html.escape(str(assignee))

    return f"""
    <html lang="id">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Notifikasi Fraud Detection System (FDS)</title>
    </head>
    <body style="background-color: #ffffff; margin: 0; padding: 0; font-family: Arial, Helvetica, sans-serif;">
        <table border="0" cellpadding="0" cellspacing="0" width="100%" style="background-color: #f4f4f4;">
            <tr>
                <td align="center" style="padding: 20px 10px;">
                    <table border="0" cellpadding="0" cellspacing="0" width="100%" style="max-width: 600px; background-color: #ffffff; border: 1px solid #e3e3e3;">
                        <tr>
                            <td align="center" bgcolor="#EC9866" style="padding: 40px 20px; color: #ffffff; font-size: 24px;">
                                Notifikasi Fraud Detection System (FDS)
                            </td>
                        </tr>
                        <tr>
                            <td style="padding: 40px 30px; color: #333333; font-size: 16px; line-height: 1.6;">
                                <p style="margin: 0 0 15px 0;">Halo Bapak/Ibu,</p>
                                <p style="margin: 0 0 25px 0;">
                                    Per <b>{hari_ini}</b>, terdapat <b>{jumlah_case} case</b> yang mengalami
                                    perubahan di lingkup <b>{assignee_esc}</b>.
                                </p>
                                <p style="margin: 0 0 35px 0;">
                                    Silahkan membuka aplikasi untuk melihat lebih detail dan menindaklanjuti case tersebut.
                                </p>
                                <table border="0" cellpadding="0" cellspacing="0" width="100%">
                                    <tr>
                                        <td align="center">
                                            <table border="0" cellpadding="0" cellspacing="0">
                                                <tr>
                                                    <td align="center" bgcolor="#EC9866" style="border-radius: 4px;">
                                                        <a href="{APP_URL}" style="display: inline-block; padding: 12px 25px; color: #ffffff; text-decoration: none; font-weight: bold; font-size: 16px;">
                                                            Fraud Detection System (FDS)
                                                        </a>
                                                    </td>
                                                </tr>
                                            </table>
                                        </td>
                                    </tr>
                                </table>
                                <p style="margin: 35px 0 0 0;">Apabila ada pertanyaan dapat menghubungi PIC di Manajemen Risiko.</p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """


def send_email(token, recipients, subject, html_body):
    """Kirim email. Return True hanya jika API membalas 2xx."""
    payload = {
        "channelId": "6017",
        "clientId": "9115",
        "sender": {"alias": "PT ---", "email": email_from},
        "recipient": {
            "to": [{"alias": r["nama"] or "-", "email": r["email"]} for r in recipients],
            "cc": [],
            "bcc": [],
        },
        "subject": subject,
        "body": {"plain": None, "html": [html_body]},
        "emailProvider": {"username": username_email, "type": "PROXY"},
        "attachment": [],
    }
    headers = {
        "x-service-id": "",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
    }
    try:
        response = requests.post(
            f"https://{source}/switching/notification/email/send",
            json=payload,
            headers=headers,
            timeout=60,
        )
        logger.info(f"Response {response.status_code}: {response.text}")
        return 200 <= response.status_code < 300
    except requests.exceptions.RequestException as e:
        logger.error(f"Gagal mengirim email: {e}")
        return False


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def run_batch_email():
    conn = None
    try:
        conn = get_db_connection()

        # 1. List yang belum dikirim
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            unsent_list = get_unsent_list(cursor)
        conn.commit()

        if not unsent_list:
            logger.info("Tidak ada antrian email (is_sent = false).")
            return

        # 2. List assignee yang perlu dikirim
        assignee_list = get_assignee_list(unsent_list)
        logger.info(f"Ditemukan {len(unsent_list)} antrian untuk {len(assignee_list)} assignee: {assignee_list}")

        token = get_token()
        if not token:
            logger.error("Token tidak didapat, proses dihentikan. Antrian tetap is_sent = false.")
            return

        for assignee in assignee_list:
            # 3. Hitung jumlah case_id per assignee
            jumlah_case, ids = count_case_per_assignee(unsent_list, assignee)
            logger.info(f"Assignee '{assignee}': {jumlah_case} case berubah ({len(ids)} baris antrian)")

            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                recipients = get_recipients(cursor, assignee)
            conn.commit()

            if not recipients:
                logger.warning(f"Lewati: tidak ada penerima untuk assignee '{assignee}'.")
                continue

            subject = f"[SIDIK Info] {jumlah_case} Case Berubah - {assignee} - {datetime.now().strftime('%d %b %Y')}"
            html_body = generate_html_body(assignee, jumlah_case)

            if send_email(token, recipients, subject, html_body):
                updated = mark_as_sent(conn, assignee)
                logger.info(
                    f"Berhasil kirim ke {[r['email'] for r in recipients]} "
                    f"untuk '{assignee}', {updated} baris ditandai is_sent = true."
                )
            else:
                logger.error(f"Gagal kirim untuk '{assignee}', antrian tetap is_sent = false.")

    except Exception as e:
        logger.exception(f"Terjadi error utama: {e}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            conn.close()
            logger.info("Koneksi database ditutup.")


if __name__ == "__main__":
    run_batch_email()
