import React from "react";

export interface SymptomDefinition {
  no: number;
  id: string;
  name: string;
  definition: string | JSX.Element;
}

export const symptomDefinitionsList: SymptomDefinition[] = [
  {
    no: 1,
    id: "JML_REK_HARI",
    name: "Jumlah Rekening/Kontrak Kredit dalam Sehari",
    definition:
      "Mendeteksi apakah ada nasabah  yang memiliki rekening kredit yang sangat besar dalam periode waktu yang singkat ( selama 1 hari ; Limit 5 kontrak )",
  },
  {
    no: 2,
    id: "JML_REK_MINGGU",
    name: "Jumlah Rekening/Kontrak Kredit dalam Seminggu",
    definition:
      "Mendeteksi apakah ada nasabah  yang memiliki rekening kredit yang sangat besar dalam periode waktu yang singkat (selama 7 hari; limit 15 kontrak)",
  },
  {
    no: 3,
    id: "OUTLET_LUA_KEWAJARAN",
    name: "Jumlah Outlet Transaksi Kredit di Luar Kewajaran",
    definition:
      "Mendeteksi Nasabah yang bertransaksi lebih dari >2 outlet yang berbeda dalam hari yang sama",
  },
  {
    no: 4,
    id: "NOMINAL_OSL_RATIO",
    name: "Jumlah Nominal Kredit & Ratio OSL Nasabah dibandingkan Outlet dalam Rentang Tertentu",
    definition: (
      <ul className="list-disc pl-5 space-y-1">
        <li>
          Mendeteksi akumulasi Nasabah pada Unit Kerja{" "}
          <strong>Collocation</strong> dengan nilai kredit aktif nasabah yang
          melebihi <strong>Rp.120juta</strong> dan memiliki total OSL aktif yang
          dimiliki nasabah &gt; <strong>5%</strong> dari total OSL di
          Collocation.
        </li>
        <li>
          Mendeteksi akumulasi Nasabah pada Unit Kerja <strong>UPC/UPS</strong>{" "}
          dengan nilai kredit aktif nasabah yang melebihi{" "}
          <strong>Rp.500juta</strong> dan memiliki total OSL aktif yang dimiliki
          nasabah &gt; <strong>5%</strong> dari total OSL di UPC/UPS.
        </li>
        <li>
          Mendeteksi akumulasi Nasabah pada Unit Kerja{" "}
          <strong>CP/CPS</strong>{" "}dengan nilai kredit aktif nasabah yang melebihi
          <strong>Rp.1 Miliar</strong>.
        </li>
      </ul>
    ),
  },
  {
    no: 5,
    id: "NOMINAL_HARI",
    name: "Jumlah Nominal Kredit dalam Sehari",
    definition:
      "Mendeteksi apakah ada nasabah  yang memiliki Nominal kredit bervariasi dalam periode waktu yang singkat ( selama 1 hari ; Limit 5 kontrak; melebihi UP Rp. 2 jt)",
  },
  {
    no: 6,
    id: "NOMINAL_MINGGU",
    name: "Jumlah Nominal Kredit dalam Seminggu",
    definition:
      "Mendeteksi apakah ada nasabah  yang memiliki Nominal kredit bervariasi dalam periode waktu yang singkat (selama 7 hari; limit 15 kontrak; melebihi Rp. 7,5 jt)",
  },
  {
    no: 7,
    id: "CIF_KTP_SAMA",
    name: "Jumlah CIF Nasabah dengan Nomor KTP/Passport yang Sama di Luar Kewajaran",
    definition: "1 Nomor KTP digunakan > 2 CIF AKTIF",
  },
  {
    no: 8,
    id: "TOPUP_BUYBACK_10M",
    name: "Jumlah Frekuensi TopUp dan Buyback dalam 10 menit",
    definition:
      "Nasabah melakukan transaksi Buyback TE dalam kurang dari waktu 10 Menit setelah Top UP TE",
  },
  {
    no: 9,
    id: "TOPUP_BUYBACK_HARI",
    name: "Jumlah Frekuensi TopUp dan Buyback dalam Sehari",
    definition:
      "Nasabah melakukan transaksi Buyback TE dalam kurun waktu singkat (1 Hari ; lebih dari 5 Transaksi)",
  },
  {
    no: 10,
    id: "TOPUP_BUYBACK_MINGGU",
    name: "Jumlah Frekuensi TopUp dan Buyback dalam Seminggu",
    definition:
      "Nasabah melakukan transaksi Buyback TE dalam kurun waktu singkat ((7 Hari ; Lebih dari 20 Transaksi)",
  },
  {
    no: 11,
    id: "GRAMASI_BUYBACK_MAKS",
    name: "Gramasi Buyback Mendekati Batas Maksimum",
    definition:
      "Nasabah melakukan Buyback TE dengan nominal gramasi relative sama dan /atau mendekati batas maksimum buyback TE dalam waktu yang berdekatan",
  },
  {
    no: 12,
    id: "RENTANG_JARAK_OUTLET",
    name: "Rentang Jarak Pencairan Gadai Melalui Outlet diluar kewajaran",
    definition:
      "Mendeteksi apakah ada nasabah  yang mendapatkan pinjaman kredit dalam 1 jam namun lokasi kedua outlet tersebut lebih dari 100km.",
  },
  {
    no: 13,
    id: "BANK_LUAR_KEWAJARAN",
    name: "Nomor Rekening Bank Pencairan Transaksi diluar kewajaran",
    definition:
      "Satu rekening bank menjadi tujuan pencairan transaksi lebih dari 3 nasabah dalam periode 7 hari terakhir",
  },
  {
    no: 14,
    id: "HP_SAMA_LUAR_KEWAJARAN",
    name: "Jumlah Penggunaan Nomor HP yang Sama di Luar Kewajaran",
    definition:
      "Satu Nomor (handphone) digunakan oleh lebih dari 1 cif aktif dalam 7 hari terakhir",
  },
  {
    no: 15,
    id: "TE_ANOMALI_OTM",
    name: "Anomali TE: One-to-Many Transfer",
    definition:
      "Mendeteksi anomali satu CIF transfer ke banyak CIF, dengan akumulasi lebih dari 5 gram dan unique CIF pengirim lebih dari 2 CIF",
  },
  {
    no: 16,
    id: "TE_ANOMALI_MTO",
    name: "Anomali TE: Many-to-One Transfer",
    definition:
      "Mendeteksi anomali banyak CIF transfer ke 1 CIF, dengan akumulasi lebih dari 5 gram dan unique CIF pengirim lebih dari 5 CIF",
  },
  {
    no: 17,
    id: "TE_VOL_MENCURIGAKAN",
    name: "Anomali TE: Frekuensi dan Volume Transaksi Mencurigakan",
    definition:
      "Mendeteksi anomali frekuensi dan volume (berat gram) di dalam transaksi (jual/beli/trf in/trf out) Tabungan Emas",
  },
];

export const symptomDefinitionsMap = new Map<string, SymptomDefinition>(
  symptomDefinitionsList.map((symptom) => [symptom.name, symptom]),
);
