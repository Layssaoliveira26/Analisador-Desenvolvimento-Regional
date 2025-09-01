# -*- coding: utf-8 -*-
"""
Dashboard interativo (Dash + Plotly) para análise de empresas.
- Lê a planilha ODS enviada.
- Cria filtros (Setor, Porte e busca por Nome).
- Mostra métricas, gráficos interativos e tabela filtrável/ordenável.

Como rodar localmente:
1) Instale as dependências (veja requirements.txt):
   pip install -r requirements.txt
2) Coloque o arquivo ODS no caminho configurado em FILE_PATH (abaixo),
   ou rode com:  python app.py --file "caminho/para/sua_planilha.ods"
3) Inicie o servidor:
   python app.py
4) Abra http://127.0.0.1:8050 no navegador.
"""
import argparse
from pathlib import Path
import pandas as pd
import plotly.express as px
from dash import Dash, html, dcc, dash_table, Input, Output, State, callback_context

# === Configuração do arquivo de dados ===
DEFAULT_FILE = "Planilha de Organização da Pesquisa BPI - Bolsa FUNCAP.ods"
DEFAULT_DIR = Path(__file__).resolve().parent
FILE_PATH = DEFAULT_DIR / DEFAULT_FILE  # ajuste aqui se necessário

# === Funções utilitárias ===
def read_first_business_sheet(path: Path) -> pd.DataFrame:
    """Lê a planilha ODS e tenta detectar a primeira aba com colunas relevantes."""
    dfs = pd.read_excel(path, sheet_name=None, engine="odf")
    target_name = None
    for sheet_name, df in dfs.items():
        if df.empty:
            continue
        # tentar promover a primeira linha a cabeçalho
        first_row = df.iloc[0].astype(str).str.strip().tolist()
        if ("Nome" in first_row) or ("Setor" in first_row):
            target_name = sheet_name
            break
    if target_name is None:
        # fallback: primeira aba não vazia
        for sheet_name, df in dfs.items():
            if not df.empty:
                target_name = sheet_name
                break
    
    df_raw = dfs[target_name].copy()
    # promover primeira linha a cabeçalho
    df_raw.columns = df_raw.iloc[0].astype(str).str.strip()
    df = df_raw.iloc[1:].reset_index(drop=True)
    # normalizar nomes
    df.columns = [str(c).strip() for c in df.columns]
    # selecionar colunas de interesse (as que existirem)
    wanted = ["Nome","Setor","CNAE","Faturamento","Porte","Número de Funcionários","Endereço"]
    available = [c for c in wanted if c in df.columns]
    df = df[available].copy()
    # limpeza básica
    for c in df.columns:
        df[c] = df[c].astype(str).str.strip()
    if "Nome" in df.columns:
        df = df[df["Nome"].str.len() > 0]
    return df

def build_metrics(df: pd.DataFrame):
    total_empresas = int(len(df))
    n_setores = int(df["Setor"].nunique()) if "Setor" in df.columns else 0
    porte_dist = df["Porte"].value_counts() if "Porte" in df.columns else pd.Series(dtype=int)
    top_setores = df["Setor"].value_counts().head(5) if "Setor" in df.columns else pd.Series(dtype=int)
    return total_empresas, n_setores, porte_dist, top_setores

def filter_df(df: pd.DataFrame, setor, porte, termo):
    out = df.copy()
    if setor and setor != "Todos":
        out = out[out["Setor"] == setor]
    if porte and porte != "Todos":
        out = out[out["Porte"] == porte]
    if termo:
        termo_lower = termo.lower()
        if "Nome" in out.columns:
            out = out[out["Nome"].str.lower().str.contains(termo_lower, na=False)]
    return out

# === App ===
def create_app(df: pd.DataFrame) -> Dash:
    app = Dash(__name__)
    app.title = "Dashboard de Empresas"
    
    setores = ["Todos"] + sorted([s for s in df["Setor"].dropna().unique()]) if "Setor" in df.columns else ["Todos"]
    portes = ["Todos"] + sorted([p for p in df["Porte"].dropna().unique()]) if "Porte" in df.columns else ["Todos"]

    # Layout
    app.layout = html.Div(style={"fontFamily": "Arial, sans-serif", "padding": "16px"}, children=[
        html.H1("Panorama de Empresas — Quixadá", style={"marginBottom": "4px"}),
        html.P("Dashboard interativo (Plotly + Dash). Use os filtros para explorar.", style={"color": "#444", "marginTop": "0"}),

        # Filtros
        html.Div(style={"display":"grid","gridTemplateColumns":"1fr 1fr 1fr","gap":"12px","margin":"12px 0 16px"}, children=[
            html.Div(children=[
                html.Label("Setor"),
                dcc.Dropdown(options=[{"label": s, "value": s} for s in setores], value="Todos", id="filtro-setor", clearable=False)
            ]),
            html.Div(children=[
                html.Label("Porte"),
                dcc.Dropdown(options=[{"label": p, "value": p} for p in portes], value="Todos", id="filtro-porte", clearable=False)
            ]),
            html.Div(children=[
                html.Label("Buscar por nome"),
                dcc.Input(id="filtro-termo", type="text", placeholder="Digite parte do nome...", debounce=True, style={"width":"100%"})
            ]),
        ]),

        # Métricas
        html.Div(id="metrics-cards", style={"display":"grid","gridTemplateColumns":"repeat(3, 1fr)","gap":"12px","marginBottom":"12px"}),

        # Gráficos
        html.Div(style={"display":"grid","gridTemplateColumns":"1fr 1fr","gap":"12px"}, children=[
            dcc.Graph(id="graf-setor"),
            dcc.Graph(id="graf-porte"),
            dcc.Graph(id="graf-faturamento"),
        ]),

        # Tabela
        html.H2("Tabela de Empresas (filtrável e ordenável)", style={"marginTop": "16px"}),
        dash_table.DataTable(
            id="tabela",
            columns=[{"name": c, "id": c} for c in df.columns],
            data=df.to_dict("records"),
            filter_action="native",
            sort_action="native",
            page_size=12,
            style_table={"overflowX":"auto"},
            style_cell={"fontFamily":"Arial", "fontSize":"14px", "padding":"8px"},
            style_header={"fontWeight":"bold", "backgroundColor":"#fafafa"},
            style_data_conditional=[
                {"if": {"state": "active"}, "backgroundColor": "#f2f2ff"},
                {"if": {"state": "selected"}, "backgroundColor": "#eaeaff"},
            ],
        ),
        html.Div(id="data-store", style={"display":"none"})
    ])

    # Callbacks
    @app.callback(
        Output("metrics-cards","children"),
        Output("graf-setor","figure"),
        Output("graf-porte","figure"),
        Output("graf-faturamento","figure"),
        Output("tabela","data"),
        Input("filtro-setor","value"),
        Input("filtro-porte","value"),
        Input("filtro-termo","value"),
        prevent_initial_call=False
    )
    def update_dashboard(setor, porte, termo):
        dff = filter_df(df, setor, porte, termo)
        total_empresas, n_setores, porte_dist, top_setores = build_metrics(dff)

        # Cards de métricas
        card_style = {"background":"#f7f7f7","borderRadius":"12px","padding":"12px","boxShadow":"0 1px 4px rgba(0,0,0,0.06)"}
        metrics = [
            html.Div(style=card_style, children=[html.Div("Total de empresas", style={"color":"#666","fontSize":"13px"}), html.Div(str(total_empresas), style={"fontSize":"26px","fontWeight":"bold"})]),
            html.Div(style=card_style, children=[html.Div("Nº de setores", style={"color":"#666","fontSize":"13px"}), html.Div(str(n_setores), style={"fontSize":"26px","fontWeight":"bold"})]),
            html.Div(style=card_style, children=[html.Div("Distribuição por porte", style={"color":"#666","fontSize":"13px"}), html.Div(" • ".join([f"{k}: {v}" for k,v in porte_dist.items()]) if not porte_dist.empty else "—", style={"fontSize":"16px"})]),
        ]

        # Gráfico por Setor (Top 12)
        if "Setor" in dff.columns and not dff["Setor"].dropna().empty:
            vc_setor = dff["Setor"].value_counts().head(12).sort_values(ascending=True)
            fig_setor = px.bar(
                vc_setor,
                orientation="h",
                labels={"value":"Quantidade", "index":"Setor"},
                title="Distribuição por Setor (Top 12)"
            )
        else:
            fig_setor = px.bar(title="Distribuição por Setor (sem dados)")

        # Gráfico por Porte
        if "Porte" in dff.columns and not dff["Porte"].dropna().empty:
            vc_porte = dff["Porte"].value_counts()
            fig_porte = px.pie(values=vc_porte.values, names=vc_porte.index, title="Participação por Porte")
        else:
            fig_porte = px.pie(title="Participação por Porte (sem dados)")

        # Gráfico por Faturamento
        if "Faturamento" in dff.columns and not dff["Faturamento"].dropna().empty:
            vc_fat = dff["Faturamento"].value_counts().head(12).sort_values(ascending=True)
            fig_fat = px.bar(vc_fat, orientation="h", labels={"value":"Quantidade","index":"Faixa de Faturamento"}, title="Distribuição por Faixa de Faturamento (Top 12)")
        else:
            fig_fat = px.bar(title="Distribuição por Faixa de Faturamento (sem dados)")

        return metrics, fig_setor, fig_porte, fig_fat, dff.to_dict("records")

    return app

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", type=str, help="Caminho para a planilha ODS")
    args = parser.parse_args()

    path = Path(args.file) if args.file else FILE_PATH
    if not path.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {path}\nEdite FILE_PATH no app.py ou passe --file.")
    df = read_first_business_sheet(path)
    app = create_app(df)
    app.run_server(debug=True)

if __name__ == "__main__":
    main()
