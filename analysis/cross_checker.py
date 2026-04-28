"""
Cruzador de Dados — Investigador
Compara dados de diferentes fontes para encontrar discrepâncias
"""
import pandas as pd
from rapidfuzz import fuzz, process
from datetime import datetime


class CrossChecker:
    def __init__(self, similarity_threshold=65):
        self.similarity_threshold = similarity_threshold

    def similar(self, a, b):
        """Calcula similaridade entre strings (0-100)"""
        if not a or not b:
            return 0
        return fuzz.token_set_ratio(str(a).lower(), str(b).lower())

    def find_recall_discrepancies(self, fda_df, anvisa_df):
        """
        Encontra produtos banidos na FDA mas ativos na ANVISA.
        Retorna DataFrame com discrepâncias.
        """
        if fda_df.empty or anvisa_df.empty:
            return pd.DataFrame()

        discrepancies = []

        for _, fda_row in fda_df.iterrows():
            fda_product = str(fda_row.get("produto", ""))

            # Busca fuzzy match na ANVISA
            if "produto" in anvisa_df.columns:
                anvisa_products = anvisa_df["produto"].astype(str).tolist()
                match = process.extractOne(
                    fda_product, anvisa_products, scorer=fuzz.token_set_ratio
                )

                if match and match[1] >= self.similarity_threshold:
                    matched_name = match[0]
                    similarity = match[1]
                    anvisa_match = anvisa_df[anvisa_df["produto"] == matched_name].iloc[0]

                    # Se o produto está ativo na ANVISA mas banido na FDA → DISCREPÂNCIA
                    anvisa_status = str(anvisa_match.get("status", "")).upper()
                    if anvisa_status in ["ATIVO", "ACTIVE", "REGISTRADO", ""]:
                        discrepancies.append(
                            {
                                "tipo": "recall",
                                "titulo": f"Produto banido nos EUA vendido no Brasil",
                                "descricao": (
                                    f"'{fda_product}' foi recalled pela FDA "
                                    f"(motivo: {fda_row.get('motivo', 'N/A')}) "
                                    f"mas parece estar ativo no Brasil como '{matched_name}'"
                                ),
                                "produto_fda": fda_product,
                                "produto_local": matched_name,
                                "similaridade": similarity,
                                "motivo_recall": fda_row.get("motivo", "N/A"),
                                "empresa": fda_row.get("empresa", "N/A"),
                                "gravidade": self._calculate_severity(fda_row),
                                "pais": "Brasil",
                                "fontes": f'["{fda_row.get("fonte", "FDA")}"]',
                                "data_detectado": datetime.utcnow(),
                            }
                        )

        return pd.DataFrame(discrepancies)

    def find_price_anomalies(self, contracts_df):
        """
        Detecta contratos com preços anômalos (desvio > 2σ da média).
        """
        if contracts_df.empty or "valor" not in contracts_df.columns:
            return pd.DataFrame()

        df = contracts_df.copy()
        df["valor"] = pd.to_numeric(df["valor"], errors="coerce")

        anomalies = []
        for categoria in df["categoria"].unique():
            cat_df = df[df["categoria"] == categoria]
            mean = cat_df["valor"].mean()
            std = cat_df["valor"].std()

            if std == 0 or pd.isna(std):
                continue

            threshold = mean + 2 * std  # 2 desvios padrão

            outliers = cat_df[cat_df["valor"] > threshold]
            for _, row in outliers.iterrows():
                desvio = (row["valor"] - mean) / std
                anomalies.append(
                    {
                        "tipo": "contract",
                        "titulo": f"Contrato suspeito: {row.get('objeto', 'N/A')}",
                        "descricao": (
                            f"Valor R$ {row['valor']:,.2f} — "
                            f"{desvio:.1f}x acima da média (R$ {mean:,.2f})"
                        ),
                        "empresa": row.get("fornecedor", "N/A"),
                        "gravidade": min(10, int(desvio)),
                        "pais": "Brasil",
                        "fontes": '["Portal da Transparência"]',
                    }
                )

        return pd.DataFrame(anomalies)

    def _calculate_severity(self, recall_row):
        """
        Calcula gravidade baseada na classificação FDA.
        Class I (risco de morte) = 10
        Class II (risco temporário) = 5-7
        Class III (improvável dano) = 2-3
        """
        classification = str(recall_row.get("classificacao", "")).upper()

        if "CLASS I" in classification:
            return 10
        elif "CLASS II" in classification:
            # Ajustar pelo motivo
            motivo = str(recall_row.get("motivo", "")).lower()
            if any(w in motivo for w in ["death", "serious", "life-threatening"]):
                return 8
            return 6
        elif "CLASS III" in classification:
            return 3
        else:
            return 5  # Desconhecido → médio

    def generate_summary(self, discrepancies_df):
        """Gera resumo das discrepâncias encontradas"""
        if discrepancies_df.empty:
            return {"total": 0, "message": "Nenhuma discrepância encontrada"}

        summary = {
            "total": len(discrepancies_df),
            "por_tipo": discrepancies_df["tipo"].value_counts().to_dict(),
            "por_gravidade": {},
            "alta_gravidade": len(discrepancies_df[discrepancies_df["gravidade"] >= 7]),
            "media_gravidade": len(
                discrepancies_df[
                    (discrepancies_df["gravidade"] >= 4)
                    & (discrepancies_df["gravidade"] < 7)
                ]
            ),
            "baixa_gravidade": len(discrepancies_df[discrepancies_df["gravidade"] < 4]),
        }

        # Top 5 mais graves
        top = discrepancies_df.nlargest(5, "gravidade")
        summary["top_5"] = top[
            ["titulo", "gravidade", "empresa"]
        ].to_dict("records")

        return summary
