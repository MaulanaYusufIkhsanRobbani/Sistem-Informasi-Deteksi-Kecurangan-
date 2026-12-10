# data_dumper.py - Place this file on the Flask/PostgreSQL Server

import os
import sys
from datetime import datetime
import psycopg2 
import graph as g



def refresh_df_and_dump_csv(table_name):
    """
    Connects to the database and dumps the specified table to a CSV file.
    """
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting dump for table: {table_name}")
    
    conn = None
    try:
        conn = g.open_conn()
        cursor = conn.cursor()
        
        output_dir = os.path.join(os.getcwd())
        os.makedirs(output_dir, exist_ok=True)
        
        file_name = os.path.join(output_dir, f"data_{table_name}.csv")

        print(f"Dumping data to {file_name}...")
        
        copy_query = f"""
            COPY {table_name} TO STDOUT WITH CSV HEADER
        """
        
        with open(file_name, "w") as f:
            f.truncate(0)
            cursor.copy_expert(copy_query, f)

        print(f"SUCCESS: Data from '{table_name}' dumped to '{file_name}'")
        
    except Exception as e:
        print(f"FATAL ERROR during data dump for {table_name}: {e}")
        sys.exit(1)
        
    finally:
        if conn:
            conn.close()

# --- Main Execution Block ---
if __name__ == "__main__":
    # The list of tables you want to dump, based on your previous input
    tables_to_dump = [
        "fds_evidence_graph_koneksi", 
        "fds_evidence_graph_trx"
    ]
    
    for table in tables_to_dump:
        refresh_df_and_dump_csv(table)

    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] ALL DUMPS COMPLETED.")