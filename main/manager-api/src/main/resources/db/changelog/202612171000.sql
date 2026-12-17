INSERT INTO `ai_model_provider`
    (`id`, `model_type`, `provider_code`, `name`, `fields`, `sort`)
VALUES
    ('SYSTEM_VAD_TenVAD', 'VAD', 'ten_vad', 'TEN VAD',
     '[{"key":"threshold","label":"检测阈值","type":"number"},{"key":"min_silence_duration_ms","label":"最小静音时长（毫秒）","type":"number"}]', 2);

INSERT INTO `ai_model_config`
    (`id`, `model_type`, `model_code`, `model_name`, `is_default`, `is_enabled`, `config_json`, `doc_link`, `sort`)
VALUES
    ('VAD_TenVAD', 'VAD', 'TenVAD', 'TEN VAD', 0, 1,
     '{"type":"ten_vad","threshold":0.5,"min_silence_duration_ms":700}',
     'https://github.com/TEN-framework/ten-vad', 2);
