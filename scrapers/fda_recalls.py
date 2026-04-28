"""
Scraper de Recalls — FDA (EUA)
Busca recalls de remédios, alimentos e dispositivos médicos
"""
import requests
import pandas as pd
from datetime import datetime, timedelta


class FDARecallScraper:
    BASE_URL = "https://api.fda.gov"

    def __init__(self):
        self.endpoints = {
            "drug": "/drug/enforcement.json",
            "food": "/food/enforcement.json",
            "device": "/device/enforcement.json",
        }

    def fetch_recalls(self, category="drug", days=365, limit=1000):
        """
        Busca recalls de uma categoria nos últimos X dias.
        category: drug, food, device
        """
        endpoint = self.endpoints.get(category)
        if not endpoint:
            raise ValueError(f"Categoria inválida: {category}. Use: drug, food, device")

        params = {"limit": limit}

        # Só filtrar por data se days > 0
        if days > 0:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            query = f'report_date:[{start_date.strftime("%Y%m%d")}+TO+{end_date.strftime("%Y%m%d")}]'
            params["search"] = query

        try:
            response = requests.get(f"{self.BASE_URL}{endpoint}", params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as e:
            print(f"Erro ao buscar recalls FDA ({category}): {e}")
            return pd.DataFrame()

        results = data.get("results", [])
        if not results:
            return pd.DataFrame()

        recalls = []
        for item in results:
            # Extrair coordenadas se disponíveis
            lat, lon = None, None
            coords = item.get("address_1", "")
            # FDA não fornece coordenadas diretamente, vamos geocodificar depois

            recalls.append(
                {
                    "produto": item.get("product_description", "N/A"),
                    "motivo": item.get("reason_for_recall", "N/A"),
                    "empresa": item.get("recalling_firm", "N/A"),
                    "data_recall": item.get("report_date", "N/A"),
                    "classificacao": item.get("classification", "N/A"),
                    "pais_origem": "USA",
                    "fonte": "FDA",
                    "status": item.get("status", "N/A"),
                    "cidade": item.get("city", "N/A"),
                    "estado": item.get("state", "N/A"),
                    "latitude": lat,
                    "longitude": lon,
                    "categoria": category,
                }
            )

        return pd.DataFrame(recalls)

    def fetch_all_categories(self, days=90):
        """Busca recalls de todas as categorias"""
        all_recalls = []
        for category in ["drug", "food", "device"]:
            df = self.fetch_recalls(category=category, days=days)
            if not df.empty:
                all_recalls.append(df)
                print(f"  FDA {category}: {len(df)} recalls encontrados")

        if all_recalls:
            return pd.concat(all_recalls, ignore_index=True)
        return pd.DataFrame()

    def get_stats(self, df):
        """Estatísticas rápidas dos recalls"""
        if df.empty:
            return {}

        stats = {
            "total": len(df),
            "por_classificacao": df["classificacao"].value_counts().to_dict(),
            "por_empresa": df["empresa"].value_counts().head(10).to_dict(),
            "por_categoria": df.get("categoria", pd.Series()).value_counts().to_dict(),
            "data_mais_recente": df["data_recall"].max(),
            "data_mais_antiga": df["data_recall"].min(),
        }
        return stats


# Teste rápido
if __name__ == "__main__":
    scraper = FDARecallScraper()
    print("Buscando recalls de remédios (últimos 30 dias)...")
    df = scraper.fetch_recalls(category="drug", days=30)
    if not df.empty:
        print(f"\nEncontrados: {len(df)} recalls")
        print(f"\nColunas: {list(df.columns)}")
        print(f"\nPrimeiros 3:")
        print(df[["produto", "motivo", "empresa", "classificacao"]].head(3).to_string())
    else:
        print("Nenhum recall encontrado.")
