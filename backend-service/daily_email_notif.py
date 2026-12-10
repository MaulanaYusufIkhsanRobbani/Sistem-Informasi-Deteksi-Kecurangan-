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

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# load_dotenv()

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

def get_db_connection():
    """Membuat dan mengembalikan objek koneksi database."""
    return psycopg2.connect(**DB_CONFIG)

def get_all_users(cursor):
    try:
        query = f"""
        SELECT 
            u.nik, 
            l.nama, 
            cast('random@gmail.com' as varchar) as email,
            --l.prim_email email,
            u.role_code, 
            case 
                when lower(l.div_name) like 'kantor wilayah%' then 'Kantor Wilayah'
                else 'Kantor Pusat'
            end as tingkat, 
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
            end as divisi_kanwil
        FROM user_mngt u 
        left join dm_tbl_sidik_list_pegawai l 
            on u.nik = l.nik_pendek
        """
        cursor.execute(query)
        logger.info("get all user success")
        return cursor.fetchall()
    except Exception as e:
        logger.error(f"Error getting all users: {e}")
        return []

def get_rekap_data(cursor, user):
    role_code = user['role_code'].lower() if user['role_code'] else ""
    tingkat = user['tingkat']
    unit_kerja = user['divisi_kanwil']
    
    sql = ""
    params = ()
    jumlah_hari = 180
    try:

        if role_code in ['mrok', 'admin'] or (role_code == 'spi' and tingkat == 'Kantor Pusat'):
            sql = f"""
                with ct_cust as (
                SELECT 
                    csc.status, 
                    csc.assignee, 
                    COUNT(csc.case_id)::INTEGER AS total
                FROM dm_tbl_sidik_case_suspicious_cust csc
                where 
                    lower(status) not in('fraud', 'non fraud', 'done', 'eskalasi') 
                    and DATE(detection_date) >= CURRENT_DATE - {jumlah_hari}                 -- ambil 90 hari terakhir aja
                GROUP BY csc.status, csc.assignee
                ),
                ct_emp as (
                SELECT 
                    cse.status, 
                    cse.assignee, 
                    COUNT(cse.case_id)::INTEGER AS total
                FROM dm_tbl_sidik_case_suspicious_emp cse
                where 
                    lower(status) not in('fraud', 'non fraud', 'done') 
                    and DATE(detection_date) >= CURRENT_DATE - {jumlah_hari}                 -- ambil 90 hari terakhir aja
                GROUP BY cse.status, cse.assignee
                )
                SELECT 
                    status,
                    assignee,
                    SUM(total) AS combined_total
                FROM (
                    SELECT status, assignee, total FROM ct_cust
                    UNION ALL
                    SELECT status, assignee, total FROM ct_emp
                ) combined_data
                GROUP BY 
                    status, 
                    assignee
                ORDER BY 
                    assignee, 
                    status
            """
        
        elif role_code == 'kanwil' or (role_code == 'spi' and tingkat != 'Kantor Pusat'):
            sql = f"""
                with ct_cust as(
                SELECT 
                    csc.status, 
                    csc.assignee, 
                    COUNT(csc.case_id)::INTEGER AS total
                FROM dm_tbl_sidik_case_suspicious_cust csc
                where 
                    lower(assignee) = lower(%s) 
                    and lower(status) not in('fraud', 'non fraud', 'done', 'eskalasi') 
                    and DATE(detection_date) >= CURRENT_DATE - {jumlah_hari}                 
                GROUP BY csc.status, csc.assignee
                ),
                ct_emp as(
                SELECT 
                    cse.status, 
                    cse.assignee, 
                    COUNT(cse.case_id)::INTEGER AS total
                FROM dm_tbl_sidik_case_suspicious_emp cse
                where 
                    lower(assignee) = lower(%s) -- Filter unit kerja untuk employee
                    and lower(status) not in('fraud', 'non fraud', 'done') 
                    and DATE(detection_date) >= CURRENT_DATE - {jumlah_hari}                 
                GROUP BY cse.status, cse.assignee
                )
                SELECT 
                    status,
                    assignee,
                    SUM(total) AS combined_total
                FROM (
                    SELECT status, assignee, total FROM ct_cust
                    UNION ALL
                    SELECT status, assignee, total FROM ct_emp
                ) combined_data
                GROUP BY 
                    status, 
                    assignee
                ORDER BY 
                    assignee, 
                    status
            """
            params = (unit_kerja, unit_kerja)

        if not sql:
            print(f"[SKIP] Role '{role_code}' tidak dikenali untuk user: {user.get('email')}")
            return None
        
        cursor.execute(sql, params)
        return cursor.fetchall()
    
    except Exception as e:
        logger.error(f"Error getting rekap data: {e}")
        return []

def generate_html_body(data_rekap, user_info):
    """Membuat template HTML untuk isi email."""
    html_table = "<table border='1' style='border-collapse: collapse; width: 50%;'><tr><th style='padding: 8px;'>Status</th>"
    
    # Wakut per hari ini
    hari_ini=datetime.now()
    hari_ini=hari_ini.strftime('%d %B %Y')

    has_assignee = data_rekap and 'assignee' in data_rekap[0]
    
    if has_assignee:
        html_table += "<th style='padding: 8px;'>Assignee</th>"
    html_table += "<th style='padding: 8px;'>Total</th></tr>"

    for row in data_rekap:
        html_table += f"<tr><td style='padding: 8px;'>{row['status']}</td>"
        if has_assignee:
            html_table += f"<td style='padding: 8px;'>{row.get('assignee', '-')}</td>"
        html_table += f"<td style='padding: 8px;'>{row['combined_total']}</td></tr>"
    html_table += "</table>"

    nama_user = user_info.get('nama')

    return f"""
    <html lang="id">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Notifikasi Sistem Deteksi </title>
        
    </head>
    <body style="background-color: #ffffff; margin: 0; padding: 0; font-family: Arial, Helvetica, sans-serif;">

        <table border="0" cellpadding="0" cellspacing="0" width="100%" style="background-color: #f4f4f4;">
            <tr>
                <td align="center" style="padding: 20px 10px;">

                    <table border="0" cellpadding="0" cellspacing="0" width="100%" style="max-width: 600px; background-color: #ffffff; border: 1px solid #e3e3e3;">

                        <tr>
                            <td align="center" bgcolor="#EC9866" style="padding: 40px 20px; color: #ffffff; font-size: 24px; font-weight: normal;">
                                Notifikasi Sistem Deteksi Anti Kecurangan (SIDIK)
                            </td>
                        </tr>

                        <tr>
                            <td style="padding: 40px 30px; color: #333333; font-size: 16px; line-height: 1.6;">
                                <p style="margin: 0 0 15px 0;">Halo Bapak/Ibu <b>{nama_user}</b>,</p>
                                <p style="margin: 0 0 25px 0;">Berikut merupakan rekap harian status case pada  </b>{hari_ini} di lingkup </b>{user_info['divisi_kanwil']}</b>:</p>
                                <p style="margin: 0 0 35px 0;">{html_table}</p>
                                <p style="margin: 0 0 35px 0;">Silahkan membuka aplikasi untuk melihat lebih detail terkait dengan case dugaan fraud atau aktifitas unprosedural yang perlu ditindaklanjuti.</p>

                                <table border="0" cellpadding="0" cellspacing="0" width="100%">
                                    <tr>
                                        <td align="center">
                                            <table border="0" cellpadding="0" cellspacing="0">
                                                <tr>
                                                    <td align="center" bgcolor="#EC9866" style="border-radius: 4px;">
                                                        <a href="https://sidik.pegadaian.co.id" style="display: inline-block; padding: 12px 25px; color: #ffffff; text-decoration: none; font-weight: bold; font-size: 16px;">
                                                            Sistem Deteksi Kecurangan (SIDIK)
                                                        </a>
                                                    </td>
                                                </tr>
                                            </table>
                                        </td>
                                    </tr>
                                </table>

                                <p style="margin: 35px 0 0 0;">Apabila ada pertanyaan dapat menghubungi PIC di Manajemen Risiko </p>
                            </td>
                        </tr>

                    </table>
                    </td>
            </tr>
        </table>

    </body>
    </html>
    """
 
# def get_token():
#     conn = http.client.HTTPSConnection("agata-dev.pegadaian.co.id")
#     payload = 'grant_type=client_credentials'
#     headers = {
#       'Content-Type': 'application/x-www-form-urlencoded',
#       'Authorization': 'Basic YThhODM2NWUtMDMzNy00YjU3LWFlY2ItMmRlY2ViYmQ4YTEyOjJmYzEzZTY0LTJmZDItNGQ3NS04NDBiLWU1N2I5Y2NlMWFkMQ=='
#     }
#     conn.request("POST", "/oauth/token", payload, headers)
#     res = conn.getresponse()
#     data = res.read()
#     data = data.decode("utf-8")
#     data = json.loads(data)
#     token = data["data"]["access_token"]
#     return token

def get_token():
    payload = {
        "grant_type": "client_credentials" 
    }

    try:
        response = requests.post(url, auth=(username_ext, password_ext), data=payload)
        response.raise_for_status()
        json_response = response.json()
        access_token = json_response["data"]["access_token"] 
        
        print(f"Token: {access_token}")
        return access_token

    except requests.exceptions.RequestException as e:
        print(f"Terjadi kesalahan saat melakukan request: {e}")
        if e.response is not None:
            print(f"Detail error: {e.response.text}")
    
def run_daily_report():
    """Fungsi utama untuk menggabungkan semua proses."""
    conn_db = None
    conn = None
    try:
        conn_db = get_db_connection()
        cursor = conn_db.cursor(cursor_factory=RealDictCursor)
        token = get_token()
        OAUTH_TOKEN = token
        # print("Token: ", OAUTH_TOKEN)


        users = get_all_users(cursor)
        print(f"Ditemukan {len(users)} user untuk diproses.")

        for user in users:
            if not user.get('email'):
                continue

            rekap = get_rekap_data(cursor, user)
            
            if rekap:
                subject = f"[SIDIK Info] Rekapitulasi Harian {user['divisi_kanwil']} - {datetime.now().strftime('%d %b %Y')}"
                html_body = generate_html_body(rekap, user)
                print(f"{email_from}")
                conn = http.client.HTTPSConnection(f"{source}")
                payload = json.dumps({
                  "channelId": "6017",
                  "clientId": "9115",
                  "sender": {
                    "alias": "PT PEGADAIAN",
                    "email": f'{email_from}'
                  },
                  "recipient": {
                    "to": [
                      {
                        "alias": "test",
                        "email": user['email']
                      }
                    ],
                    "cc": [],
                    "bcc": []
                  },
                  "subject": subject,
                  "body": {
                    "plain": None,
                    "html": [
                      html_body
                    ]
                  },
                  "emailProvider": {
                    "username": f"{username_email}",
                    "type": "PROXY"
                  },
                  "attachment": []
                })
                headers = {
                  'x-service-id': '',
                  'Content-Type': 'application/json',
                  'Authorization': f'Bearer {OAUTH_TOKEN}'
                }
                
                # is_sent = [subject, html_body]
                is_sent = conn.request("POST", "/switching/notification/email/send", payload, headers)
                res = conn.getresponse()
                data = res.read()
                print(data.decode("utf-8"))
                # print(headers)
                # is_sent = send_email(user['email'], subject, html_body)
                if is_sent:
                    # print(is_sent)
                    print(f"Berhasil mengirim email ke: {user['nama']} ({user['email']}) di unit kerja {user['divisi_kanwil']}")
            else:
                print(f"Lewati: Tidak ada data rekap untuk unit kerja {user['divisi_kanwil']} serta user {user['email']}")

    except Exception as e:
        print(f"Terjadi Error Utama: {e}")
    finally:
        if conn_db:
            cursor.close()
            conn_db.close()
            print("Koneksi database ditutup.")

if __name__ == "__main__":
    run_daily_report()