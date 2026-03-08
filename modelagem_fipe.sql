-- =============================================================================
-- MODELAGEM DE DADOS FIPE - FENIX
-- Versão: 1.1
-- Data: 2025-03-01
-- Descrição: Script completo de criação das tabelas do domínio FIPE
--              com nomenclatura padronizada (prefixo fipe_)
-- =============================================================================

-- =============================================================================
-- 1. TABELAS DE DOMÍNIO (LOOKUP) - DOMÍNIO FIPE
-- =============================================================================

-- Tabela de tipos de combustível da FIPE
CREATE TABLE IF NOT EXISTS fenix.tb_fipe_combustivel (
    sg_fipe_combustivel character varying(2) NOT NULL,
    nm_fipe_combustivel character varying(30) NOT NULL,
    ds_fipe_combustivel character varying(100),
    dt_criacao timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_tb_fipe_combustivel PRIMARY KEY (sg_fipe_combustivel)
);

-- Comentários
COMMENT ON TABLE fenix.tb_fipe_combustivel IS 'Tabela de domínio dos tipos de combustível da FIPE';
COMMENT ON COLUMN fenix.tb_fipe_combustivel.sg_fipe_combustivel IS 'Sigla do combustível (G=Gasolina, A=Álcool, D=Diesel, F=Flex, GN=Gás Natural, E=Elétrico, H=Híbrido)';
COMMENT ON COLUMN fenix.tb_fipe_combustivel.nm_fipe_combustivel IS 'Nome completo do combustível';

-- Inserção dos combustíveis existentes nos dados da FIPE
INSERT INTO fenix.tb_fipe_combustivel (sg_fipe_combustivel, nm_fipe_combustivel, ds_fipe_combustivel) VALUES
('G', 'Gasolina', 'Veículo a gasolina'),
('A', 'Álcool', 'Veículo a álcool/etanol'),
('D', 'Diesel', 'Veículo a diesel'),
('F', 'Flex', 'Veículo flex (gasolina/álcool)'),
('GN', 'Gás Natural', 'Veículo a gás natural veicular (GNV)'),
('E', 'Elétrico', 'Veículo elétrico'),
('H', 'Híbrido', 'Veículo híbrido')
ON CONFLICT (sg_fipe_combustivel) DO NOTHING;


-- Tabela de tipos de veículo da FIPE
CREATE TABLE IF NOT EXISTS fenix.tb_fipe_tipo_veiculo (
    cd_fipe_tipo_veiculo serial NOT NULL,
    nm_fipe_tipo_veiculo character varying(30) NOT NULL,
    ds_fipe_tipo_veiculo character varying(100),
    dt_criacao timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_tb_fipe_tipo_veiculo PRIMARY KEY (cd_fipe_tipo_veiculo)
);

-- Comentários
COMMENT ON TABLE fenix.tb_fipe_tipo_veiculo IS 'Tabela de domínio dos tipos de veículo da FIPE (Automóveis, Motos, Caminhões, etc)';

-- Inserção dos tipos conhecidos na FIPE
INSERT INTO fenix.tb_fipe_tipo_veiculo (nm_fipe_tipo_veiculo, ds_fipe_tipo_veiculo) VALUES
('Automóveis', 'Carros de passeio'),
('Motos', 'Motocicletas'),
('Caminhões', 'Caminhões e veículos de carga'),
('Ônibus', 'Ônibus e micro-ônibus')
ON CONFLICT DO NOTHING;


-- =============================================================================
-- 2. TABELA MESTRE - FIPE
-- =============================================================================

CREATE TABLE IF NOT EXISTS fenix.tb_fipe (
    cd_fipe integer NOT NULL,
    sg_fipe_combustivel character varying(2) NOT NULL,
    nm_fipe_marca character varying(50) NOT NULL,
    nm_fipe_modelo character varying(100) NOT NULL,
    cd_fipe_tipo_veiculo integer,
    dt_criacao timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
    dt_atualizacao timestamp,
    
    CONSTRAINT pk_tb_fipe PRIMARY KEY (cd_fipe, sg_fipe_combustivel),
    
    CONSTRAINT fk_fipe_combustivel FOREIGN KEY (sg_fipe_combustivel)
        REFERENCES fenix.tb_fipe_combustivel (sg_fipe_combustivel)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    
    CONSTRAINT fk_fipe_tipo_veiculo FOREIGN KEY (cd_fipe_tipo_veiculo)
        REFERENCES fenix.tb_fipe_tipo_veiculo (cd_fipe_tipo_veiculo)
        ON UPDATE CASCADE
        ON DELETE SET NULL
);

-- Comentários
COMMENT ON TABLE fenix.tb_fipe IS 'Tabela mestre dos veículos cadastrados na FIPE. Cada código FIPE pode ter múltiplos combustíveis com preços diferentes.';
COMMENT ON COLUMN fenix.tb_fipe.cd_fipe IS 'Código FIPE do veículo (identificador único por modelo)';
COMMENT ON COLUMN fenix.tb_fipe.sg_fipe_combustivel IS 'Sigla do tipo de combustível (parte da PK)';
COMMENT ON COLUMN fenix.tb_fipe.nm_fipe_marca IS 'Nome da marca do veículo (ex: Fiat, Volkswagen)';
COMMENT ON COLUMN fenix.tb_fipe.nm_fipe_modelo IS 'Nome completo do modelo do veículo';
COMMENT ON COLUMN fenix.tb_fipe.cd_fipe_tipo_veiculo IS 'Código do tipo de veículo (FK para tb_fipe_tipo_veiculo)';
COMMENT ON COLUMN fenix.tb_fipe.dt_criacao IS 'Data de criação do registro';
COMMENT ON COLUMN fenix.tb_fipe.dt_atualizacao IS 'Data da última atualização do registro';

-- Índices para a tabela tb_fipe
CREATE INDEX IF NOT EXISTS idx_fipe_marca ON fenix.tb_fipe (nm_fipe_marca);
CREATE INDEX IF NOT EXISTS idx_fipe_modelo ON fenix.tb_fipe (nm_fipe_modelo);
CREATE INDEX IF NOT EXISTS idx_fipe_tipo ON fenix.tb_fipe (cd_fipe_tipo_veiculo);


-- =============================================================================
-- 3. TABELA HISTÓRICO - FIPE_HISTORICO
-- =============================================================================

CREATE TABLE IF NOT EXISTS fenix.tb_fipe_historico (
    cd_fipe integer NOT NULL,
    sg_fipe_combustivel character varying(2) NOT NULL,
    nr_fipe_ano_fabricacao integer NOT NULL,
    nr_fipe_mes_referencia integer NOT NULL,
    nr_fipe_ano_referencia integer NOT NULL,
    nr_fipe_preco numeric(12,2) NOT NULL,
    dt_fipe_carga timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT pk_tb_fipe_historico PRIMARY KEY (
        cd_fipe, 
        sg_fipe_combustivel,
        nr_fipe_ano_fabricacao, 
        nr_fipe_mes_referencia, 
        nr_fipe_ano_referencia
    ),
    
    CONSTRAINT fk_fipe_historico_fipe FOREIGN KEY (cd_fipe, sg_fipe_combustivel)
        REFERENCES fenix.tb_fipe (cd_fipe, sg_fipe_combustivel)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    
    -- Validações
    CONSTRAINT chk_fipe_hist_mes_ref CHECK (nr_fipe_mes_referencia BETWEEN 1 AND 12),
    CONSTRAINT chk_fipe_hist_ano_ref CHECK (nr_fipe_ano_referencia >= 1980 AND nr_fipe_ano_referencia <= 2100),
    CONSTRAINT chk_fipe_hist_ano_fab CHECK (nr_fipe_ano_fabricacao >= 0), -- 0 representa "0Km"
    CONSTRAINT chk_fipe_hist_preco CHECK (nr_fipe_preco > 0)
);

-- Comentários
COMMENT ON TABLE fenix.tb_fipe_historico IS 'Tabela de histórico de preços FIPE. Armazena o preço de cada veículo por ano de fabricação, mês e ano de referência.';
COMMENT ON COLUMN fenix.tb_fipe_historico.cd_fipe IS 'Código FIPE do veículo (parte da FK e PK)';
COMMENT ON COLUMN fenix.tb_fipe_historico.sg_fipe_combustivel IS 'Sigla do combustível (parte da FK e PK)';
COMMENT ON COLUMN fenix.tb_fipe_historico.nr_fipe_ano_fabricacao IS 'Ano de fabricação do veículo (0 = 0Km)';
COMMENT ON COLUMN fenix.tb_fipe_historico.nr_fipe_mes_referencia IS 'Mês de referência da tabela FIPE (1-12)';
COMMENT ON COLUMN fenix.tb_fipe_historico.nr_fipe_ano_referencia IS 'Ano de referência da tabela FIPE';
COMMENT ON COLUMN fenix.tb_fipe_historico.nr_fipe_preco IS 'Preço do veículo na data de referência';
COMMENT ON COLUMN fenix.tb_fipe_historico.dt_fipe_carga IS 'Data/hora da carga do registro';

-- Índices para performance
CREATE INDEX IF NOT EXISTS idx_fipe_hist_ano_fab ON fenix.tb_fipe_historico (nr_fipe_ano_fabricacao);
CREATE INDEX IF NOT EXISTS idx_fipe_hist_ref ON fenix.tb_fipe_historico (nr_fipe_ano_referencia, nr_fipe_mes_referencia);
CREATE INDEX IF NOT EXISTS idx_fipe_hist_preco ON fenix.tb_fipe_historico (nr_fipe_preco);
CREATE INDEX IF NOT EXISTS idx_fipe_hist_carga ON fenix.tb_fipe_historico (dt_fipe_carga);

-- Índice composto para consultas por período
CREATE INDEX IF NOT EXISTS idx_fipe_hist_periodo ON fenix.tb_fipe_historico (cd_fipe, sg_fipe_combustivel, nr_fipe_ano_referencia, nr_fipe_mes_referencia);


-- =============================================================================
-- 4. VIEW PARA CONSULTA SIMPLIFICADA
-- =============================================================================

CREATE OR REPLACE VIEW fenix.vw_fipe_completo AS
SELECT 
    f.cd_fipe,
    f.nm_fipe_marca,
    f.nm_fipe_modelo,
    f.sg_fipe_combustivel,
    c.nm_fipe_combustivel,
    t.nm_fipe_tipo_veiculo,
    h.nr_fipe_ano_fabricacao,
    h.nr_fipe_mes_referencia,
    h.nr_fipe_ano_referencia,
    h.nr_fipe_preco,
    h.dt_fipe_carga
FROM fenix.tb_fipe f
LEFT JOIN fenix.tb_fipe_combustivel c ON f.sg_fipe_combustivel = c.sg_fipe_combustivel
LEFT JOIN fenix.tb_fipe_tipo_veiculo t ON f.cd_fipe_tipo_veiculo = t.cd_fipe_tipo_veiculo
INNER JOIN fenix.tb_fipe_historico h 
    ON f.cd_fipe = h.cd_fipe 
    AND f.sg_fipe_combustivel = h.sg_fipe_combustivel;

COMMENT ON VIEW fenix.vw_fipe_completo IS 'View consolidada com todos os dados FIPE para facilitar consultas';


-- =============================================================================
-- 5. FUNÇÃO PARA ATUALIZAR dt_atualizacao
-- =============================================================================

CREATE OR REPLACE FUNCTION fenix.fn_fipe_atualizar_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.dt_atualizacao = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger para tb_fipe
DROP TRIGGER IF EXISTS trg_fipe_atualizacao ON fenix.tb_fipe;
CREATE TRIGGER trg_fipe_atualizacao
    BEFORE UPDATE ON fenix.tb_fipe
    FOR EACH ROW
    EXECUTE FUNCTION fenix.fn_fipe_atualizar_timestamp();


-- =============================================================================
-- 6. SCRIPT DE CARGA EXEMPLO (Setembro/2025)
-- =============================================================================

/*
-- Exemplo de como carregar dados do arquivo mensal da FIPE:

-- Passo 1: Inserir/atualizar veículos na tb_fipe
INSERT INTO fenix.tb_fipe (cd_fipe, sg_fipe_combustivel, nm_fipe_marca, nm_fipe_modelo, cd_fipe_tipo_veiculo)
SELECT DISTINCT
    fipeid,
    combustivel,
    marca,
    modelo,
    (SELECT cd_fipe_tipo_veiculo FROM fenix.tb_fipe_tipo_veiculo WHERE nm_fipe_tipo_veiculo = tipo)
FROM staging_fipe_set2025  -- tabela temporária com dados do arquivo
ON CONFLICT (cd_fipe, sg_fipe_combustivel) 
DO UPDATE SET
    nm_fipe_marca = EXCLUDED.nm_fipe_marca,
    nm_fipe_modelo = EXCLUDED.nm_fipe_modelo,
    dt_atualizacao = CURRENT_TIMESTAMP;

-- Passo 2: Inserir histórico de preços
INSERT INTO fenix.tb_fipe_historico (
    cd_fipe, 
    sg_fipe_combustivel, 
    nr_fipe_ano_fabricacao, 
    nr_fipe_mes_referencia, 
    nr_fipe_ano_referencia, 
    nr_fipe_preco
)
SELECT 
    fipeid,
    combustivel,
    CASE WHEN ano = '0Km' THEN 0 ELSE ano::integer END,
    9,  -- mês de referência (setembro)
    2025,  -- ano de referência
    valor
FROM staging_fipe_set2025
ON CONFLICT (cd_fipe, sg_fipe_combustivel, nr_fipe_ano_fabricacao, nr_fipe_mes_referencia, nr_fipe_ano_referencia)
DO UPDATE SET
    nr_fipe_preco = EXCLUDED.nr_fipe_preco,
    dt_fipe_carga = CURRENT_TIMESTAMP;
*/


-- =============================================================================
-- 7. CONSULTAS ÚTEIS
-- =============================================================================

/*
-- Último preço de um veículo específico na FIPE
SELECT * FROM fenix.vw_fipe_completo
WHERE cd_fipe = 10014
ORDER BY nr_fipe_ano_referencia DESC, nr_fipe_mes_referencia DESC
LIMIT 1;

-- Evolução de preço de um veículo ao longo do tempo na FIPE
SELECT 
    nr_fipe_ano_referencia,
    nr_fipe_mes_referencia,
    nr_fipe_preco
FROM fenix.tb_fipe_historico
WHERE cd_fipe = 10014 
  AND sg_fipe_combustivel = 'G'
  AND nr_fipe_ano_fabricacao = 2000
ORDER BY nr_fipe_ano_referencia, nr_fipe_mes_referencia;

-- Comparativo de preços por combustível na FIPE
SELECT 
    sg_fipe_combustivel,
    AVG(nr_fipe_preco) as preco_medio,
    MIN(nr_fipe_preco) as preco_minimo,
    MAX(nr_fipe_preco) as preco_maximo
FROM fenix.tb_fipe_historico
WHERE nr_fipe_ano_referencia = 2025 AND nr_fipe_mes_referencia = 9
GROUP BY sg_fipe_combustivel;

-- Veículos que tiveram maior variação de preço no último mês na FIPE
SELECT 
    f.nm_fipe_marca,
    f.nm_fipe_modelo,
    f.sg_fipe_combustivel,
    h_atual.nr_fipe_preco as preco_atual,
    h_anterior.nr_fipe_preco as preco_anterior,
    ROUND(((h_atual.nr_fipe_preco - h_anterior.nr_fipe_preco) / h_anterior.nr_fipe_preco * 100), 2) as variacao_percentual
FROM fenix.tb_fipe f
JOIN fenix.tb_fipe_historico h_atual 
    ON f.cd_fipe = h_atual.cd_fipe AND f.sg_fipe_combustivel = h_atual.sg_fipe_combustivel
JOIN fenix.tb_fipe_historico h_anterior 
    ON f.cd_fipe = h_anterior.cd_fipe AND f.sg_fipe_combustivel = h_anterior.sg_fipe_combustivel
WHERE h_atual.nr_fipe_ano_referencia = 2025 AND h_atual.nr_fipe_mes_referencia = 9
  AND h_anterior.nr_fipe_ano_referencia = 2025 AND h_anterior.nr_fipe_mes_referencia = 8
ORDER BY variacao_percentual DESC
LIMIT 10;

-- Busca de veículos por marca na FIPE
SELECT DISTINCT
    cd_fipe,
    nm_fipe_modelo,
    sg_fipe_combustivel
FROM fenix.tb_fipe
WHERE nm_fipe_marca = 'Fiat'
ORDER BY nm_fipe_modelo;
*/

-- =============================================================================
-- FIM DO SCRIPT
-- =============================================================================
