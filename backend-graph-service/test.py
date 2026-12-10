import pandas as pd
import numpy as np

df_koneksi = pd.read_csv('data_fds_evidence_graph_koneksi.csv')

df_koneksi = df_koneksi.iloc[:, :1000000]  # Select only the first 1,000,000 columns

df_koneksi.to_csv('data_fds_evidence_graph_koneksi.csv', index=False)  # Save the limited DataFrame to a new CSV file

df_trx = pd.read_csv('data_fds_evidence_graph_trx.csv')

df_trx = df_trx.iloc[:, :1000000]  # Select only the first 1,000,000 columns

df_trx.to_csv('data_fds_evidence_graph_trx.csv', index=False)  # Save the limited DataFrame to a new CSV file