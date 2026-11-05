from datetime import datetime

ARQ_USUARIOS = "usuarios.csv"
ARQ_ACESSOS = "acessos.csv"
ARQ_BLOQUEADAS = "bloqueadas.txt"

def ler_arquivo(nome_arquivo):
    dados = []
    try:
        arquivo = open(nome_arquivo, "r", encoding="utf-8")
        for linha in arquivo:
            linha = linha.strip()
            if linha != "":
                dados.append(linha.split(";"))
        arquivo.close()
    except FileNotFoundError:
        pass
    return dados

def salvar_usuarios(usuarios):
    arquivo = open(ARQ_USUARIOS, "w", encoding="utf-8")
    for u in usuarios:
        arquivo.write(";".join(u) + "\n")
    arquivo.close()

def ler_bloqueadas():
    bloqueadas = []
    try:
        arquivo = open(ARQ_BLOQUEADAS, "r", encoding="utf-8")
        for linha in arquivo:
            if linha.strip() != "":
                bloqueadas.append(linha.strip().upper())
        arquivo.close()
    except FileNotFoundError:
        arquivo = open(ARQ_BLOQUEADAS, "w", encoding="utf-8")
        arquivo.write("PC-99\nNOTEBOOK-EXTERNO\n")
        arquivo.close()
        bloqueadas = ["PC-99", "NOTEBOOK-EXTERNO"]

    return bloqueadas

def mascarar(matricula):
    return matricula[:2] + "*" * (len(matricula) - 2)

def ler_hora(mensagem):
    while True:
        try:
            hora = int(input(mensagem))

            if hora >= 0 and hora <= 23:
                return hora

            print("A hora deve ser entre 0 e 23.")

        except ValueError:
            print("Digite apenas números.")

def buscar_usuario(usuarios, matricula):
    for u in usuarios:
        if u[1] == matricula:
            return u

    return None

def escolher_perfil():
    print("\n=== PERFIL DO USUÁRIO ===")
    print("1 - Estudante")
    print("2 - Professor")
    print("3 - Administrador")

    opcao = input("Escolha o perfil: ").strip()

    if opcao == "1":
        return "estudante"
    elif opcao == "2":
        return "professor"
    elif opcao == "3":
        return "administrador"
    else:
        return None

def cadastrar_usuario():
    usuarios = ler_arquivo(ARQ_USUARIOS)

    nome = input("Nome: ").strip().replace(";", ",")
    matricula = input("Matrícula: ").strip().replace(";", ",")

    if nome == "" or matricula == "":
        print("Nome e matrícula são obrigatórios.")
        return

    if buscar_usuario(usuarios, matricula) != None:
        print("Essa matrícula já está cadastrada.")
        return

    perfil = escolher_perfil()

    if perfil == None:
        print("Opção de perfil inválida.")
        return

    inicio = ler_hora("Hora inicial permitida: ")
    fim = ler_hora("Hora final permitida: ")

    if inicio >= fim:
        print("A hora inicial precisa ser menor que a final.")
        return

    obs = input("Observações: ").replace(";", ",")

    usuarios.append([
        nome,
        matricula,
        perfil,
        str(inicio),
        str(fim),
        obs
    ])

    salvar_usuarios(usuarios)

    print("Usuário cadastrado com sucesso!")

def listar_usuarios():
    usuarios = ler_arquivo(ARQ_USUARIOS)

    if len(usuarios) == 0:
        print("Nenhum usuário cadastrado.")
        return

    for u in usuarios:
        print(
            f"{u[0]} | {mascarar(u[1])} | {u[2]} | "
            f"{u[3]}h às {u[4]}h | {u[5]}"
        )

def revelar_matricula():
    usuarios = ler_arquivo(ARQ_USUARIOS)

    nome = input("Nome do usuário: ").strip().lower()

    for u in usuarios:
        if u[0].lower() == nome:
            print(f"Matrícula de {u[0]}: {u[1]}")
            return

    print("Usuário não encontrado.")

def editar_usuario():
    usuarios = ler_arquivo(ARQ_USUARIOS)

    matricula = input("Matrícula do usuário: ").strip()
    u = buscar_usuario(usuarios, matricula)

    if u == None:
        print("Usuário não encontrado.")
        return

    print("Deixe em branco para manter o valor atual.")

    novo_nome = input(f"Nome ({u[0]}): ").strip().replace(";", ",")

    if novo_nome != "":
        u[0] = novo_nome

    if input("Deseja alterar o perfil? (s/n): ").strip().lower() == "s":

        novo_perfil = escolher_perfil()

        if novo_perfil != None:
            u[2] = novo_perfil
        else:
            print("Opção inválida. Mantendo o perfil anterior.")

    if input("Alterar horário? (s/n): ").strip().lower() == "s":
        inicio = ler_hora("Hora inicial: ")
        fim = ler_hora("Hora final: ")

        if inicio < fim:
            u[3] = str(inicio)
            u[4] = str(fim)
        else:
            print("Horário inválido, mantendo o anterior.")

    nova_obs = input(f"Observações ({u[5]}): ").replace(";", ",")

    if nova_obs != "":
        u[5] = nova_obs

    salvar_usuarios(usuarios)

    print("Usuário atualizado!")

def excluir_usuario():
    usuarios = ler_arquivo(ARQ_USUARIOS)

    matricula = input("Matrícula do usuário: ").strip()
    u = buscar_usuario(usuarios, matricula)

    if u == None:
        print("Usuário não encontrado.")
        return

    if input(f"Confirma excluir {u[0]}? (s/n): ").strip().lower() != "s":
        print("Exclusão cancelada.")
        return

    usuarios.remove(u)
    salvar_usuarios(usuarios)

    print("Usuário excluído!")


def analisar_risco(usuario, hora, maquina, resultado):
    pontos = 0
    motivos = []

    inicio = int(usuario[3])
    fim = int(usuario[4])

    if maquina in ler_bloqueadas():
        pontos = pontos + 3
        motivos.append("máquina está na lista de bloqueadas")

    if hora < inicio or hora >= fim:
        pontos = pontos + 2
        motivos.append(f"fora do horário permitido ({inicio}h às {fim}h)")

    if resultado == "falha":
        pontos = pontos + 1
        motivos.append("a tentativa de acesso falhou")

    if hora < 7 or hora >= 22:
        pontos = pontos + 1
        motivos.append("laboratório fechado nesse horário")

    if pontos >= 3:
        nivel = "CRITICO"
    elif pontos >= 1:
        nivel = "SUSPEITO"
    else:
        nivel = "NORMAL"

    if len(motivos) == 0:
        explicacao = "nenhuma irregularidade encontrada"
    else:
        explicacao = ", ".join(motivos)

    return nivel, explicacao


def registrar_acesso():
    usuarios = ler_arquivo(ARQ_USUARIOS)

    matricula = input("Matrícula: ").strip()
    usuario = buscar_usuario(usuarios, matricula)

    if usuario == None:
        print("Usuário não encontrado.")
        return

    maquina = input(
        "Máquina de origem (ex: PC-01): "
    ).strip().upper().replace(";", ",")

    if maquina == "":
        print("Informe a máquina.")
        return

    resultado = input(
        "Resultado (sucesso/falha): "
    ).strip().lower()

    if resultado != "sucesso" and resultado != "falha":
        print("Resultado inválido.")
        return

    # Pega automaticamente a data e a hora do computador
    agora = datetime.now()

    data = agora.strftime("%d/%m/%Y")
    hora = agora.strftime("%H:%M")

    # A análise de risco utiliza somente a hora inteira
    hora_risco = agora.hour

    nivel, explicacao = analisar_risco(
        usuario, hora_risco, maquina, resultado
    )

    # Salva a matrícula já mascarada
    arquivo = open(ARQ_ACESSOS, "a", encoding="utf-8")

    arquivo.write(
        f"{mascarar(matricula)};{data};{hora};{maquina};"
        f"{resultado};{nivel};{explicacao}\n"
    )

    arquivo.close()

    if maquina in ler_bloqueadas():
        print("*** ALERTA: acesso vindo de máquina bloqueada! ***")

    print("\n=== ACESSO REGISTRADO ===")
    print(f"Matrícula: {mascarar(matricula)}")
    print(f"Data: {data}")
    print(f"Horário: {hora}")
    print(f"Classificação: {nivel}")
    print(f"Motivo: {explicacao}")

def consultar_acessos():
    acessos = ler_arquivo(ARQ_ACESSOS)

    if len(acessos) == 0:
        print("Nenhum acesso registrado.")
        return

    for a in acessos:
        print(
            f"{a[0]} | {a[1]} | {a[2]} | {a[3]} | "
            f"{a[4]} | {a[5]} -> {a[6]}"
        )

def menu():
    while True:
        print("\n=== SentinelaLog ===")
        print("1 - Cadastrar usuário")
        print("2 - Listar usuários")
        print("3 - Editar usuário")
        print("4 - Excluir usuário")
        print("5 - Revelar matrícula")
        print("6 - Registrar acesso")
        print("7 - Consultar acessos")
        print("0 - Sair")

        op = input("Opção: ").strip()

        try:
            if op == "1":
                cadastrar_usuario()

            elif op == "2":
                listar_usuarios()

            elif op == "3":
                editar_usuario()

            elif op == "4":
                excluir_usuario()

            elif op == "5":
                revelar_matricula()

            elif op == "6":
                registrar_acesso()

            elif op == "7":
                consultar_acessos()

            elif op == "0":
                print("Saindo...")
                break

            else:
                print("Opção inválida.")

        except Exception as erro:
            print(f"Erro inesperado: {erro}")
menu()