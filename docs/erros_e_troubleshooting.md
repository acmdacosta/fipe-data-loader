# Tratamento de Erros e Correções

A estrutura da API do `fipe_loader` prevê a maior quantidade de problemas vindos de dados sujos comuns em planilhas passadas por e-mail, como: Tipagens equivocadas, hífens, combustíveis não padronizados e colunas vazias.

## Lista de Erros Comuns

### "ValueError: invalid literal for int() with base 10: 'Zero KM'"

**Motivo:** A FIPE pode emitir relatórios com o nome de `Ano de Fabricação` como `0Km`, `0 KM` ou `ZERO KM`. E nosso código estava esperando apenas um tipo de string estática antes de assumir como `int(X)`.

**Solução:** O software tem tratamento nativo de `0Km`, e estendemos as verificações:
\`\`\`python
# Converte ano para inteiro suportando o 'Zero KM' além do '0KM' normal da Fipe e os joga como valor 0.
df['ano'] = df['ano'].apply(lambda x: 0 if str(x).strip().upper() in ('0KM', 'ZERO KM') else int(x))
\`\`\`

### "psycopg2.errors.CardinalityViolation: ON CONFLICT DO UPDATE command cannot affect row a second time"

**Motivo:** Um batch enviado de inserções teve `cd_fipe` e `sg_fipe_combustivel` duplicado. A rotina tenta fazer INSERT/UPDATE ao mesmo tempo e o servidor PostgreSQL devolve falha de integridade.

**Solução:** Remoção de duplicidades no código antes do merge ao invés de buscar a linha toda duplicada é baseada na subchave real da modelagem utilizando o subset de (`fipeid` e `combustivel`).
\`\`\`python
df_fipe = df[['fipeid', 'combustivel', 'marca', 'modelo']].drop_duplicates(subset=['fipeid', 'combustivel'], keep='last')
\`\`\`

### "ValidationError: Erros de integridade referencial: ['Combustível não cadastrado: Gasolina']"

**Motivo:** As siglas validadas na base de dados (`fenix.tb_fipe_combustivel`) são abreviações limpas das matrizes: Ex: `G`, `A`, `D`, `F`, `H`, etc. Porém a nova planilha pode ter retornado do consultor preenchida interiramente com o valor longo.

**Solução:** Adicionamos na classe uma estrutura `self.COMBUSTIVEL_MAP` para servir de base e conversão durante o pandas loading:
\`\`\`python
# Trata dinamicamente
df['combustivel'] = df['combustivel'].map(lambda x: self.COMBUSTIVEL_MAP.get(x, x))
\`\`\`
Assim as strings "GASOLINA" viram "G", "HÍBRIDO" viram "H" sem que o usuário precise pre-tocar a planilha excel original.
