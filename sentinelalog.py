from datetime import datetime

ARQ_USUARIOS = "usuarios.csv"
ARQ_ACESSOS = "acessos.csv"
ARQ_BLOQUEADAS = "bloqueadas.txt"
ARQ_LOG = "auditoria.csv"

def registrar_auditoria(operacao, afetado, executor):
    agora = datetime.now().strftime("%d/%m/%Y  %H:%M:%S")
    arquivo = open(ARQ_LOG, "a", encoding="utf-8")
    arquivo.write(f"{agora};{operacao};{afetado};{executor} \n")
    arquivo.close()

def consultar_auditoria():
    log = ler_arquivo(ARQ_LOG)
    if len(log) == 0:
        print("Nenhum registro de auditoria")
        return
    for l in log:
        print(f"{l[0]} | {l[1]} | afetado: {mascarar(l[2])} | por: {mascarar(l[3])}")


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


def salvar_acesso(matricula, data, horario, maquina, resultado, nivel, explicacao):
    arquivo = open(ARQ_ACESSOS, "a", encoding="utf-8")
    arquivo.write(f"{matricula};{data};{horario};{maquina};{resultado};{nivel};{explicacao}\n")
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
        arquivo.close()
    return bloqueadas


def criar_admin_padrao():
    usuarios = ler_arquivo(ARQ_USUARIOS)
    if len(usuarios) == 0:
        usuarios.append(["Ana", "ADM001", "administrador", "0", "24", "conta padrão", "admin123"])
        salvar_usuarios(usuarios)
        print("Primeira execução: conta de administrador criada.")
        print("Matrícula: ADM001 | Senha: admin123")


def mascarar(matricula):
    return matricula[:2] + "*" * (len(matricula) - 2)


def ler_hora(mensagem):
    while True:
        try:
            hora = int(input(mensagem))
            if hora >= 0 and hora <= 24:
                return hora
            print("A hora deve ser entre 0 e 24.")
        except ValueError:
            print("Digite apenas números.")


def buscar_usuario(usuarios, matricula):
    for u in usuarios:
        if u[1] == matricula:
            return u
    return None


def perfil_valido(perfil):
    return perfil == "estudante" or perfil == "professor" or perfil == "administrador"


def horario_padrao(perfil):
    if perfil == "estudante":
        return 7, 18
    elif perfil == "professor":
        return 7, 22
    else:
        return 0, 24


def maquina_do_laboratorio(maquina):
    if not maquina.startswith("PC-"):
        return False
    try:
        numero = int(maquina[3:])
    except ValueError:
        return False
    return numero >= 1 and numero <= 30


def ler_senha(mensagem):
    senha = input(mensagem).strip()
    if len(senha) < 4 or ";" in senha:
        print("A senha precisa ter pelo menos 4 caracteres e não pode ter ';'.")
        return None
    return senha
    

def analisar_risco(usuario, hora, maquina, resultado):
    pontos = 0
    motivos = []
    inicio = int(usuario[3])
    fim = int(usuario[4])

    if maquina in ler_bloqueadas():
        pontos = pontos + 3
        motivos.append("máquina está na lista de bloqueadas")
    elif not maquina_do_laboratorio(maquina):
        pontos = pontos + 3
        motivos.append("máquina não pertence ao laboratório (PC-01 a PC-30)")

    if hora < inicio or hora >= fim:
        pontos = pontos + 2
        motivos.append(f"fora do horário permitido ({inicio}h às {fim}h)")

    if resultado == "falha":
        pontos = pontos + 1
        motivos.append("senha incorreta")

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


def mostrar_analise(maquina, nivel, explicacao):
    if maquina in ler_bloqueadas():
        print("*** ALERTA: acesso vindo de máquina bloqueada! ***")
    elif not maquina_do_laboratorio(maquina):
        print("*** ALERTA: acesso vindo de máquina desconhecida! ***")
    print(f"Classificação: {nivel}")
    print(f"Motivo: {explicacao}")


def fazer_login():
    usuarios = ler_arquivo(ARQ_USUARIOS)
    matricula = input("Matrícula: ").strip()
    senha = input("Senha: ").strip()
    maquina = input("Máquina (ex: PC-01): ").strip().upper().replace(";", ",")
    if maquina == "":
        print("Informe a máquina.")
        return None

    usuario = buscar_usuario(usuarios, matricula)
    if usuario == None:
        print("Matrícula ou senha incorreta.")
        return None

    if usuario[6] == senha:
        resultado = "sucesso"
    else:
        resultado = "falha"

    agora = datetime.now()
    hora = agora.hour
    nivel, explicacao = analisar_risco(usuario, hora, maquina, resultado)

    fora_do_horario = hora < int(usuario[3]) or hora >= int(usuario[4])
    maquina_proibida = maquina in ler_bloqueadas() or not maquina_do_laboratorio(maquina)
    negado = resultado == "sucesso" and (fora_do_horario or maquina_proibida)
    if negado:
        resultado = "falha"
        explicacao = explicacao + " (acesso negado)"

    salvar_acesso(matricula, agora.strftime("%d/%m/%Y"), agora.strftime("%H:%M"),
                  maquina, resultado, nivel, explicacao)

    if negado:
        registrar_auditoria("LOGIN_NEGADO", matricula, matricula)        
        print("ACESSO NEGADO.")
        mostrar_analise(maquina, nivel, explicacao)
        return None
    if resultado == "falha":
        print("Matrícula ou senha incorreta.")
        return None

    print(f"\nBem-vindo(a), {usuario[0]}! Perfil: {usuario[2]}")
    registrar_auditoria("LOGIN", matricula, matricula)
    if nivel != "NORMAL":
        mostrar_analise(maquina, nivel, explicacao)
    return usuario


def cadastrar_usuario(logado):
    usuarios = ler_arquivo(ARQ_USUARIOS)

    nome = input("Nome: ").strip().replace(";", ",")
    matricula = input("Matrícula: ").strip().replace(";", ",")
    if nome == "" or matricula == "":
        print("Nome e matrícula são obrigatórios.")
        return
    if len(matricula) < 3:
        print("A matrícula precisa ter pelo menos 3 caracteres.")
        return
    if buscar_usuario(usuarios, matricula) != None:
        print("Essa matrícula já está cadastrada.")
        return

    perfil = input("Perfil (estudante/professor/administrador): ").strip().lower()
    if not perfil_valido(perfil):
        print("Perfil inválido.")
        return

    senha = ler_senha("Senha inicial: ")
    if senha == None:
        return
    obs = input("Observações: ").replace(";", ",")  

    inicio, fim = horario_padrao(perfil)
    usuarios.append([nome, matricula, perfil, str(inicio), str(fim), obs, senha])
    salvar_usuarios(usuarios)
    print(f"Usuário cadastrado! Horário permitido: {inicio}h às {fim}h")
    registrar_auditoria("CADASTRO", matricula, logado[1])


def listar_usuarios():
    usuarios = ler_arquivo(ARQ_USUARIOS)
    if len(usuarios) == 0:
        print("Nenhum usuário cadastrado.")
        return
    for u in usuarios:
        print(f"{u[0]} | {mascarar(u[1])} | {u[2]} | {u[3]}h às {u[4]}h | {u[5]}")


def revelar_matricula(logado):
    usuarios = ler_arquivo(ARQ_USUARIOS)
    nome = input("Nome do usuário: ").strip().lower()
    encontrou = False
    
    for u in usuarios:
        if u[0].lower() == nome:
            print(f"Matrícula de {u[0]} ({u[2]}): {u[1]}")
            registrar_auditoria("REVELAR_MATRICULA", u[1], logado[1])
            encontrou = True
    if not encontrou:
        print("Usuário não encontrado.")


def editar_usuario(logado):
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

    if u[1] == logado[1]:
        print("Você não pode mudar o seu próprio perfil.")
    else:
        novo_perfil = input(f"Perfil ({u[2]}): ").strip().lower()
        if perfil_valido(novo_perfil):
            u[2] = novo_perfil
            inicio, fim = horario_padrao(novo_perfil)
            u[3] = str(inicio)
            u[4] = str(fim)
            print(f"Horário ajustado para o padrão do perfil: {inicio}h às {fim}h")
        elif novo_perfil != "":
            print("Perfil inválido, mantendo o anterior.")

    if input(f"Alterar horário ({u[3]}h às {u[4]}h)? (s/n): ").strip().lower() == "s":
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

    if input("Redefinir senha? (s/n): ").strip().lower() == "s":
        senha = ler_senha("Nova senha: ")
        if senha != None:
            u[6] = senha

    salvar_usuarios(usuarios)
    registrar_auditoria("EDICAO", u[1], logado[1])
    print("Usuário atualizado!")


def excluir_usuario(logado):
    usuarios = ler_arquivo(ARQ_USUARIOS)
    matricula = input("Matrícula do usuário: ").strip()
    u = buscar_usuario(usuarios, matricula)
    if u == None:
        print("Usuário não encontrado.")
        return
    if u[1] == logado[1]:
        print("Você não pode excluir a própria conta.")
        return
    if input(f"Confirma excluir {u[0]}? (s/n): ").strip().lower() != "s":
        print("Exclusão cancelada.")
        return
    usuarios.remove(u)
    salvar_usuarios(usuarios)
    registrar_auditoria("EXCLUSAO", u[1], logado[1])
    print("Usuário excluído!")


def registrar_acesso_manual(logado):
    usuarios = ler_arquivo(ARQ_USUARIOS)
    matricula = input("Matrícula: ").strip()
    usuario = buscar_usuario(usuarios, matricula)
    if usuario == None:
        print("Usuário não encontrado.")
        return

    maquina = input("Máquina de origem (ex: PC-01): ").strip().upper().replace(";", ",")
    if maquina == "":
        print("Informe a máquina.")
        return

    resultado = input("Resultado (sucesso/falha): ").strip().lower()
    if resultado != "sucesso" and resultado != "falha":
        print("Resultado inválido.")
        return

    try:
        hora = int(input("Hora do acesso (0 a 23): "))
    except ValueError:
        print("Hora inválida.")
        return
    if hora < 0 or hora > 23:
        print("Hora inválida.")
        return

    nivel, explicacao = analisar_risco(usuario, hora, maquina, resultado)
    data = datetime.now().strftime("%d/%m/%Y")
    salvar_acesso(matricula, data, f"{hora:02d}:00", maquina, resultado, nivel, explicacao)
    registrar_auditoria("ACESSO_MANUAL", matricula, logado[1])
    mostrar_analise(maquina, nivel, explicacao)


def consultar_acessos(matricula):
    acessos = ler_arquivo(ARQ_ACESSOS)
    encontrou = False
    for a in acessos:
        if matricula == "" or a[0] == matricula:
            print(f"{mascarar(a[0])} | {a[1]} {a[2]} | {a[3]} | {a[4]} | {a[5]} -> {a[6]}")
            encontrou = True
    if not encontrou:
        print("Nenhum acesso encontrado.")


def meus_dados(logado):
    usuarios = ler_arquivo(ARQ_USUARIOS)
    u = buscar_usuario(usuarios, logado[1])
    print(f"Nome: {u[0]}")
    print(f"Matrícula: {u[1]}")
    print(f"Perfil: {u[2]}")
    print(f"Horário permitido: {u[3]}h às {u[4]}h")
    print(f"Observações: {u[5]}")


def alterar_minha_senha(logado):
    usuarios = ler_arquivo(ARQ_USUARIOS)
    u = buscar_usuario(usuarios, logado[1])
    if input("Senha atual: ").strip() != u[6]:
        print("Senha atual incorreta.")
        return
    senha = ler_senha("Nova senha: ")
    if senha == None:
        return
    u[6] = senha
    salvar_usuarios(usuarios)
    registrar_auditoria("ALTERAR_SENHA", logado[1], logado[1])
    print("Senha alterada!")


def menu_admin(logado):
    while True:
        print("\n=== SentinelaLog | ADMINISTRADOR ===")
        print("1 - Cadastrar usuário")
        print("2 - Listar usuários")
        print("3 - Editar usuário")
        print("4 - Excluir usuário")
        print("5 - Revelar matrícula")
        print("6 - Registrar acesso manual (simulação)")
        print("7 - Consultar todos os acessos")
        print("8 - Alterar minha senha")
        print("9 - Consultar log de auditoria")
        print("0 - Sair da conta")
        op = input("Opção: ").strip()

        try:
            if op == "1":
                cadastrar_usuario(logado)
            elif op == "2":
                listar_usuarios()
            elif op == "3":
                editar_usuario(logado)
            elif op == "4":
                excluir_usuario(logado)
            elif op == "5":
                revelar_matricula(logado)
            elif op == "6":
                registrar_acesso_manual(logado)
            elif op == "7":
                consultar_acessos("")
            elif op == "8":
                alterar_minha_senha(logado)
            elif op == "9":
                consultar_auditoria()
                registrar_auditoria("CONSULTA_LOG", "-", logado[1])
            elif op == "0":
                break
            else:
                print("Opção inválida.")
        except Exception as erro:
            print(f"Erro inesperado: {erro}")


def menu_comum(logado):
    while True:
        print(f"\n=== SentinelaLog | {logado[2].upper()} ===")
        print("1 - Meus dados")
        print("2 - Meus acessos")
        print("3 - Alterar minha senha")
        if logado[2] == "professor":
            print("4 - Listar usuários")
        print("0 - Sair da conta")
        op = input("Opção: ").strip()

        try:
            if op == "1":
                meus_dados(logado)
            elif op == "2":
                consultar_acessos(logado[1])
            elif op == "3":
                alterar_minha_senha(logado)
            elif op == "4" and logado[2] == "professor":
                listar_usuarios()
            elif op == "0":
                break
            else:
                print("Opção inválida.")
        except Exception as erro:
            print(f"Erro inesperado: {erro}")


def main():
    criar_admin_padrao()
    while True:
        print("\n===== SentinelaLog =====")
        print("1 - Entrar")
        print("0 - Fechar programa")
        op = input("Opção: ").strip()

        try:
            if op == "1":
                logado = fazer_login()
                if logado != None:
                    if logado[2] == "administrador":
                        menu_admin(logado)
                    else:
                        menu_comum(logado)
            elif op == "0":
                print("Saindo...")
                break
            else:
                print("Opção inválida.")
        except Exception as erro:
            print(f"Erro inesperado: {erro}")


main()
