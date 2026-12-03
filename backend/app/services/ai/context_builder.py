import datetime
from typing import Tuple
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func
from ...models import User, Transaction, InstallmentPurchase, CreditCard, Category, RecurringRule
from ..financial_engine import (
    get_dashboard_analytics,
    calculate_budgets_metrics,
    is_tx_overdue,
    is_tx_pending,
    MONTH_NAMES_PT
)


def format_currency_br(val: float) -> str:
    """Formata valor em Real brasileiro determinístico (ex: R$ 1.250,00)."""
    val = round(val or 0.0, 2)
    formatted = f"{val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def build_financial_context(
    db: Session,
    user: User,
    month: int = None,
    year: int = None
) -> Tuple[str, str]:
    """
    Constrói o contexto financeiro mínimo, agregado e anonimizado do usuário,
    utilizando estritamente a fonte de verdade determinística do Finnk.
    Retorna: (system_prompt, period_label)
    """
    today = datetime.date.today()
    sel_month = month or today.month
    sel_year = year or today.year

    # 1. Indicadores do período selecionado
    analytics = get_dashboard_analytics(db, user, sel_month, sel_year)
    period_label = analytics.get("selected_period", f"{MONTH_NAMES_PT.get(sel_month, '')}/{sel_year}")

    # 2. Indicadores do mês anterior para comparativos
    prev_m = 12 if sel_month == 1 else sel_month - 1
    prev_y = sel_year - 1 if sel_month == 1 else sel_year
    prev_analytics = get_dashboard_analytics(db, user, prev_m, prev_y)
    prev_period_label = prev_analytics.get("selected_period", f"{MONTH_NAMES_PT.get(prev_m, '')}/{prev_y}")

    # Cálculos determinísticos de variação
    curr_exp = analytics.get("period_expense_total", 0.0)
    prev_exp = prev_analytics.get("period_expense_total", 0.0)
    exp_diff = round(curr_exp - prev_exp, 2)
    exp_pct = round(((curr_exp - prev_exp) / prev_exp) * 100, 1) if prev_exp > 0 else 0.0
    var_sign = "+" if exp_diff >= 0 else "-"

    # 3. Categorias de gastos do período
    cat_dist = analytics.get("category_distribution", [])
    cats_lines = []
    for c in cat_dist[:8]:
        cats_lines.append(f"- {c.get('name')}: {format_currency_br(c.get('amount'))} ({c.get('percentage')}%)")
    cats_text = "\n".join(cats_lines) if cats_lines else "- Nenhuma despesa categorizada neste período."

    # 4. Contas / compromissos pendentes ou atrasados (mês atual e próximos)
    pending_txs = db.query(Transaction).filter(
        Transaction.user_id == user.id,
        Transaction.type == "DESPESA",
        Transaction.status.in_(["PENDENTE", "PREVISTA", "ATRASADA"]),
        Transaction.is_adjustment == False,
        Transaction.payment_method != "TRANSFERENCIA",
        or_(
            and_(Transaction.due_date.isnot(None), Transaction.due_date >= datetime.date(sel_year, sel_month, 1)),
            and_(Transaction.due_date.is_(None), Transaction.date >= datetime.date(sel_year, sel_month, 1))
        )
    ).order_by(
        func.coalesce(Transaction.due_date, Transaction.date).asc()
    ).limit(10).all()

    upcoming_lines = []
    for t in pending_txs:
        ref_d = t.due_date or t.date
        date_str = ref_d.strftime("%d/%m/%Y")
        st_lbl = "ATRASADA" if is_tx_overdue(t, today) else "PENDENTE"
        upcoming_lines.append(f"- {t.title}: {format_currency_br(t.amount)} (vencimento: {date_str}, status: {st_lbl})")
    upcoming_text = "\n".join(upcoming_lines) if upcoming_lines else "- Nenhum compromisso pendente próximo identificado."

    # 5. Compras parceladas ativas e total em parcelas futuras
    installments = db.query(InstallmentPurchase).filter(
        InstallmentPurchase.user_id == user.id
    ).order_by(InstallmentPurchase.created_at.desc()).limit(6).all()

    inst_lines = []
    total_future_installments_amount = 0.0
    total_future_installments_count = 0
    for inst in installments:
        all_inst_txs = db.query(Transaction).filter(
            Transaction.installment_id == inst.id,
            Transaction.status != "CANCELADA"
        ).all()
        paid_txs = [t for t in all_inst_txs if t.status in ["PAGA", "RECEBIDA"]]
        unpaid_txs = [t for t in all_inst_txs if t.status in ["PENDENTE", "PREVISTA", "ATRASADA"]]
        unpaid_sum = round(sum(t.amount for t in unpaid_txs), 2)
        total_future_installments_amount += unpaid_sum
        total_future_installments_count += len(unpaid_txs)
        inst_lines.append(
            f"- {inst.title}: total {format_currency_br(inst.total_amount)} em {inst.total_installments}x "
            f"({len(paid_txs)}/{inst.total_installments} pagas | {len(unpaid_txs)} parcelas restantes somando {format_currency_br(unpaid_sum)})"
        )
    if installments:
        inst_lines.append(
            f"- Total consolidado em parcelas restantes/futuras: {format_currency_br(total_future_installments_amount)} ({total_future_installments_count} parcelas em aberto)"
        )
    inst_text = "\n".join(inst_lines) if inst_lines else "- Nenhuma compra parcelada ativa cadastrada."

    # 6. Cartões de Crédito e Utilização
    cards_usage = analytics.get("cards_usage", [])
    cards_lines = []
    for card in sorted(cards_usage, key=lambda x: x.get("used_percentage", 0), reverse=True):
        used_amt = round((card.get("limit_total", 0.0) or 0.0) - (card.get("available_limit", 0.0) or 0.0), 2)
        cards_lines.append(
            f"- {card.get('name')}: limite total {format_currency_br(card.get('limit_total'))} | "
            f"utilizado {format_currency_br(used_amt)} ({card.get('used_percentage')}%) | "
            f"disponível {format_currency_br(card.get('available_limit'))} | "
            f"fatura do período {format_currency_br(card.get('invoice_amount'))}"
        )
    cards_text = "\n".join(cards_lines) if cards_lines else "- Nenhum cartão de crédito cadastrado."

    # 7. Recorrências Ativas (Despesas Fixas vs. Renda Mensal)
    active_rules = db.query(RecurringRule).filter(
        RecurringRule.user_id == user.id,
        RecurringRule.is_active == True
    ).all()
    fixed_exp_rules = [r for r in active_rules if r.type == "DESPESA" and r.frequency == "MENSAL"]
    fixed_inc_rules = [r for r in active_rules if r.type == "RECEITA" and r.frequency == "MENSAL"]
    total_fixed_exp = round(sum(r.amount for r in fixed_exp_rules), 2)
    ref_income = analytics.get("period_income_total", 0.0) or round(sum(r.amount for r in fixed_inc_rules), 2)
    fixed_pct = round((total_fixed_exp / ref_income) * 100, 1) if ref_income > 0 else 0.0

    rec_lines = []
    for r in fixed_exp_rules:
        rec_lines.append(f"- {r.title} (Despesa fixa mensal): {format_currency_br(r.amount)} (dia {r.due_day or r.start_date.day})")
    for r in fixed_inc_rules:
        rec_lines.append(f"- {r.title} (Receita recorrente mensal): {format_currency_br(r.amount)} (dia {r.due_day or r.start_date.day})")
    if fixed_exp_rules:
        rec_lines.append(
            f"- Total de despesas fixas recorrentes mensais: {format_currency_br(total_fixed_exp)} "
            f"({fixed_pct}% da renda mensal de {format_currency_br(ref_income)})"
        )
    rec_text = "\n".join(rec_lines) if rec_lines else "- Nenhuma recorrência ativa cadastrada."

    # 8. Compromissos futuros nos próximos 3 meses
    future_total = analytics.get("future_commitments_total", 0.0)
    next_months_lines = [f"- Total geral de compromissos futuros pendentes (a partir de amanhã): {format_currency_br(future_total)}"]
    nm, ny = sel_month, sel_year
    for _ in range(3):
        nm += 1
        if nm > 12:
            nm = 1
            ny += 1
        m_exp = db.query(func.sum(Transaction.amount)).filter(
            Transaction.user_id == user.id,
            Transaction.type == "DESPESA",
            Transaction.status.in_(["PENDENTE", "PREVISTA", "ATRASADA"]),
            Transaction.is_adjustment == False,
            Transaction.payment_method != "TRANSFERENCIA",
            func.extract('month', Transaction.date) == nm,
            func.extract('year', Transaction.date) == ny
        ).scalar() or 0.0
        next_months_lines.append(f"- {MONTH_NAMES_PT.get(nm, '')}/{ny}: {format_currency_br(m_exp)} comprometidos")
    future_text = "\n".join(next_months_lines)

    # 9. Orçamentos do período
    budgets = calculate_budgets_metrics(db, user.id, sel_month, sel_year)
    budget_lines = []
    for b in budgets[:8]:
        st = "ULTRAPASSADO" if b["is_exceeded"] else ("ATENÇÃO" if b["is_warning"] else "DENTRO DA META")
        budget_lines.append(
            f"- {b['category_name']}: gasto {format_currency_br(b['spent_amount'])} de {format_currency_br(b['monthly_limit'])} "
            f"({b['percentage_used']}% | disponível: {format_currency_br(b['remaining_amount'])} | {st})"
        )
    budgets_text = "\n".join(budget_lines) if budget_lines else "- Nenhum orçamento mensal cadastrado para este período."

    inc_rec = analytics.get('total_income_received') if analytics.get('total_income_received') is not None else analytics.get('income_received')
    inc_exp = analytics.get('total_income_expected') if analytics.get('total_income_expected') is not None else analytics.get('income_expected')
    exp_paid = analytics.get('total_expense_paid') if analytics.get('total_expense_paid') is not None else analytics.get('expense_paid')
    exp_pend = analytics.get('total_expense_pending') if analytics.get('total_expense_pending') is not None else analytics.get('expense_pending')
    exp_over = analytics.get('total_overdue') if analytics.get('total_overdue') is not None else analytics.get('overdue_amount')

    # 10. Montagem do prompt do sistema com diretrizes estritas
    system_prompt = f"""Você é o Assistente Virtual do Finnk, o aplicativo de organização financeira pessoal.
Sua missão é responder de forma cordial, clara, prática e transparente em Português do Brasil.

DIRETRIZES FUNDAMENTAIS:
1. Utilize ESTRITAMENTE os valores do contexto financeiro oficial abaixo. NUNCA invente movimentações, valores, categorias, tendências ou parcelas.
2. Não realize cálculos próprios ou adivinhações: todos os totais, saldos, percentuais e variações oficiais já foram calculados pelo sistema do Finnk.
3. Diferencie sempre valores já REALIZADOS (pagos/recebidos) de valores PREVISTOS (pendentes/futuros) e do Saldo Projetado.
4. Explique que o Saldo Real considera o dinheiro disponível em conta hoje, enquanto o Saldo Projetado projeta o saldo ao final do mês após receitas e despesas previstas.
5. Se não houver dados suficientes no contexto para responder com precisão, informe isso explicitamente e com educação.
6. A assistência é estritamente de consulta (leitura) e orientação prática; você não pode e não deve cadastrar, alterar ou excluir dados financeiros.
7. Não dê conselhos de investimento de risco nem faça promessas financeiras; ofereça sugestões responsáveis de organização e planejamento.
8. FORMATAÇÃO LIMPA: NUNCA utilize asteriscos no texto. Não use asteriscos duplos (**) para negrito e não use asterisco (*) para tópicos. Escreva em texto limpo e direto, com quebras de linha normais entre os parágrafos e marcadores de traço simples (-) ou números (1., 2.) quando listar itens.

--- CONTEXTO FINANCEIRO OFICIAL DETERMINÍSTICO (FINNK) ---
Período Analisado: {period_label}
Saldo Atual (Real): {format_currency_br(analytics.get('current_balance'))}
Saldo Projetado ao Final do Período: {format_currency_br(analytics.get('projected_balance'))}
Total de Receitas no Período: {format_currency_br(analytics.get('period_income_total'))} (Recebidas: {format_currency_br(inc_rec)} | Previstas: {format_currency_br(inc_exp)})
Total de Despesas no Período: {format_currency_br(analytics.get('period_expense_total'))} (Pagas: {format_currency_br(exp_paid)} | Pendentes: {format_currency_br(exp_pend)} | Atrasadas: {format_currency_br(exp_over)})

Comparativo com Período Anterior ({prev_period_label}):
- Despesas no Período Anterior: {format_currency_br(prev_exp)}
- Despesas no Período Atual: {format_currency_br(curr_exp)}
- Variação Nominal: {var_sign} {format_currency_br(abs(exp_diff))} ({exp_pct}%)

Gastos por Categoria ({period_label}):
{cats_text}

Cartões de Crédito e Utilização:
{cards_text}

Próximos Compromissos e Contas Pendentes:
{upcoming_text}

Compromissos Futuros nos Próximos Meses:
{future_text}

Compras Parceladas Ativas:
{inst_text}

Despesas Fixas e Recorrências Ativas:
{rec_text}

Orçamentos Mensais ({period_label}):
{budgets_text}
---------------------------------------------------------
"""
    return system_prompt.strip(), period_label
