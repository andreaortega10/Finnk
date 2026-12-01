# FINNK — Organizador Financeiro 💰

O **FINNK** é uma aplicação completa e responsiva (*Mobile-First*) projetada para simplificar o controle financeiro pessoal com rigor contábil. Ele reúne gestão de contas financeiras, receitas, despesas, cartões de crédito, faturas, compras parceladas, recorrências, orçamentos mensais, projeções de saldo e um **Assistente Virtual com Inteligência Artificial (Google Gemini)**, mantendo uma única lógica financeira centralizada em todas as telas.

---

## 🌐 Visualizar a Aplicação Online (Firebase Hosting)

Você pode acessar e testar o **FINNK** diretamente pelo navegador, sem precisar instalar nada localmente:

* **Aplicação Web (Firebase Hosting):** [https://finnk-69cc7.web.app](https://finnk-69cc7.web.app)
* **API Backend (Render):** [https://finnk.onrender.com](https://finnk.onrender.com) *(Documentação Swagger em `/docs`)*
* **App Android (APK v1.1.0):** [`frontend/android/app/build/outputs/apk/debug/app-debug.apk`](frontend/android/app/build/outputs/apk/debug/app-debug.apk)

### 👤 Conta Demonstrativa (Apresentação Acadêmica)

Para explorar todas as funcionalidades já populadas com histórico mensal, cartões, compras parceladas, orçamentos e consultas ao Assistente de IA, utilize o perfil demonstrativo exclusivo:

| Campo | Credencial |
| :--- | :--- |
| **Nome** | `Gabriela Ortega` |
| **E-mail** | `gabriela.ortega.demo@finnk.com` |
| **Senha** | `12345678` |

> **Nota:** Como a API Backend está hospedada no plano gratuito do Render, a primeira requisição após um período de inatividade pode levar alguns segundos para acordar o servidor (*cold start*). As navegações seguintes utilizam cache inteligente em memória e respondem instantaneamente.

---

## 🚀 Funcionalidades Principais

* **🧮 Lógica Financeira Única e Centralizada:** Todas as telas (*Início*, *Contas Financeiras*, *Transações*, *Análise Geral*, *Orçamentos* e *Assistente de IA*) consomem o mesmo motor financeiro determinístico, diferenciando rigorosamente **Saldo Atual (Real)** de **Saldo Projetado**.
* **📊 Análise Geral (Dashboard):** Visão consolidada do período com saldo atual, saldo projetado com data de referência, evolução mensal dos últimos 6 meses, distribuição percentual por categoria, status dos compromissos (pagos, pendentes e atrasados) e uso de cartões.
* **🏦 Contas Financeiras Isoladas, Projeções e Transferências:** Cada conta possui saldo atual e projetado próprios. Oferece projeções para **Fim do Mês, 7, 30, 90 dias e período personalizado**, além de **Transferências entre Contas** que movimentam saldos sem inflar receitas ou despesas consolidadas.
* **💳 Cartões de Crédito, Faturas e Parcelamentos:** Controle de limite total, limite disponível em tempo real, fechamento e vencimento de faturas. Compras parceladas validam o limite disponível e distribuem automaticamente eventuais diferenças de centavos na última parcela.
* **🔁 Recorrências Inteligentes:** Automação de receitas e despesas recorrentes (Mensal, Semanal ou Anual) tratadas estritamente como **previsões** (`PENDENTE`) até a confirmação manual, com suporte a data de encerramento e horizonte padrão limitado de 6 meses.
* **🎯 Orçamentos Mensais por Categoria:** Definição de limites mensais com cálculo automático do valor utilizado, percentual consumido e saldo disponível a partir das despesas elegíveis, com indicadores visuais (*Dentro da Meta*, *Em Atenção ≥ 80%* e *Ultrapassado ≥ 100%*).
* **🤖 Assistente Virtual com IA (Google Gemini):** Chat conversacional em modo somente leitura que responde perguntas sobre balanço mensal, maiores categorias, comparativos com o mês anterior, vencimentos próximos, compras parceladas e explicação de saldos, utilizando exclusivamente os cálculos oficiais do FINNK.
* **🔔 Alertas Automáticos & Central de Ajuda:** Notificações de vencimentos próximos, compromissos atrasados e limites de orçamento, além de uma aba **Como Utilizar** detalhada com regras e exemplos numéricos.
* **📱 Interface Mobile-First + Android (APK):** Layout responsivo em tons pastéis, otimizado para smartphones e empacotado com Capacitor para Android.

---

## 🛠️ Tecnologias Utilizadas

### Frontend (Web / Mobile)
* **React + Vite:** Construção rápida da SPA com componentização moderna e cache inteligente de navegação.
* **TailwindCSS:** Design responsivo (*Mobile-First*) com identidade visual limpa em tons pastéis.
* **Recharts & Lucide React:** Gráficos interativos de evolução mensal e distribuição por categoria, com ícones leves.
* **Firebase Authentication & Hosting:** Autenticação integrada (incluindo login com Google) e hospedagem web rápida.
* **Capacitor:** Empacotamento nativo da aplicação web para Android (APK).

### Backend (API & Inteligência Artificial)
* **Python + FastAPI:** API REST de alta performance com documentação interativa OpenAPI.
* **SQLAlchemy & Pydantic:** Modelagem relacional, consultas otimizadas em lote e validação estrita de contratos.
* **JWT (JSON Web Tokens):** Autenticação segura e isolamento completo de dados por usuário.
* **Google Gemini API (`httpx`):** Integração desacoplada com o assistente financeiro conversacional.
* **Pytest:** Suíte automatizada com **29 testes** cobrindo regras contábeis, projeções, recorrências, parcelamentos, orçamentos, isolamento e IA.

### Infraestrutura e Banco de Dados
* **PostgreSQL (Neon):** Banco de dados relacional na nuvem.
* **Render:** Hospedagem da API Backend em produção.
* **Firebase Hosting:** Hospedagem estática da aplicação web ([https://finnk-69cc7.web.app](https://finnk-69cc7.web.app)).

---

## ⚙️ Como Executar o Projeto Localmente

### Pré-requisitos
* [Node.js](https://nodejs.org/en/) (v18+)
* [Python](https://www.python.org/) (3.11+)
* Gerenciadores `npm` e `pip`

### 1. Clonando o repositório
```bash
git clone https://github.com/andreaortega10/Finnk.git
cd Finnk
```

### 2. Rodando o Backend (FastAPI)
```bash
cd backend
python -m venv venv
# Linux/macOS:
source venv/bin/activate
# Windows (PowerShell):
venv\Scripts\Activate.ps1

pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```
A API ficará disponível em `http://127.0.0.1:8000` (Swagger em `http://127.0.0.1:8000/docs`).

### 3. Rodando o Frontend (React + Vite)
Em um novo terminal:
```bash
cd frontend
npm install
npm run dev
```
O aplicativo abrirá no navegador (por padrão em `http://localhost:5173`).

### 4. Executando os Testes Automatizados
Na raiz do projeto:
```bash
python -m pytest backend/tests/ -v
```

---

## 🚀 Deploy no Firebase Hosting

Para publicar novas alterações do frontend no Firebase Hosting:
```bash
cd frontend
npm run build
npx firebase-tools deploy --only hosting
```

---

## 📱 Gerando o APK Android

Para compilar o arquivo APK atualizado e instalar em dispositivos Android:
1. Certifique-se de possuir o JDK (17+) e o [Android Studio](https://developer.android.com/studio) configurados.
2. Na pasta `frontend`, gere a build de produção e sincronize com o Capacitor:
```bash
npm run build
npx cap sync android
```
3. Compile o APK diretamente via Gradle (ou abra no Android Studio com `npx cap open android`):
```bash
cd android
./gradlew assembleDebug   # Windows: .\gradlew.bat assembleDebug
```
O arquivo gerado estará disponível em `frontend/android/app/build/outputs/apk/debug/app-debug.apk`.

---

## 🛡️ Licença

Este projeto foi idealizado e desenvolvido como uma aplicação de uso pessoal/acadêmico fechada. Proibida reprodução não autorizada.
