# PC Optimizer Avançado

Este é um otimizador para computador avançado que ajuda a analisar o uso de CPU, memória e disco, limpar arquivos temporários e sugerir ajustes de desempenho.

## Funcionalidades

- Mostra informações de uso de CPU, memória e disco
- Diagnóstico de temperatura de hardware quando disponível
- Visão dos processos que mais consomem recursos
- Limpeza profunda de cache, arquivos temporários e logs
- Limpeza da lixeira do Windows
- Aplicação de ajustes de performance com otimizações de registro
- Desativação de hibernação para ganhar espaço e velocidade
- Remoção de bloatware básico no Windows
- Ferramentas de reparo: SFC, DISM e CHKDSK
- Personalização: transparência, animações e menu de contexto

## Requisitos

- Python 3.8+
- Dependências:
  - `psutil`

## Instalação

```bash
pip install -r requirements.txt
```

## Uso

### Linha de comando

```bash
python optimizer.py --status
python optimizer.py --clean-temp
python optimizer.py --set-priority
python optimizer.py --diagnose
```

### Interface gráfica

```bash
python app.py
```

## Observações

- Alguns recursos mais avançados estão disponíveis apenas no Windows.
- Execute como administrador para limpeza profunda, remoção de bloatware e reparos do sistema.
- Reinicie o Windows após aplicar otimizações de registro.
