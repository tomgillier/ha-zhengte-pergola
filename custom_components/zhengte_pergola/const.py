"""Constantes pour l'integration Zhengte/Mirador Pergola (Tuya Cloud)."""

DOMAIN = "zhengte_pergola"

CONF_ACCESS_ID = "access_id"
CONF_ACCESS_SECRET = "access_secret"
CONF_REGION = "region"
CONF_DEVICE_ID = "device_id"
CONF_UID = "uid"  # UID du compte app lie (Cloud > Devices > Link App Account)

REGION_ENDPOINTS = {
    "eu": "https://openapi.tuyaeu.com",
    "us": "https://openapi.tuyaus.com",
    "cn": "https://openapi.tuyacn.com",
    "in": "https://openapi.tuyain.com",
}

# ---------------------------------------------------------------------------
# DP codes confirmes empiriquement le 20/07/2026 sur une pergola bioclimatique
# Hesperide EVORA / app Mirador (fabricant Zhengte, modelId Tuya "eostuw").
#
# IMPORTANT: ce device n'a PAS de schema d'instructions "standard" cote Tuya
# (categorie "zigbeecm", /v1.0/.../functions renvoie vide). Ses DP existent
# uniquement dans le "Things Data Model" custom du fabricant. Consequence
# critique: l'API v1.0 /iot-03/devices/{id}/commands rejette TOUJOURS ces DP
# avec l'erreur 2008 "command or value not support", meme sur des valeurs
# parfaitement valides. Seule l'API v2.0 "Send Property"/"Query Properties"
# fonctionne (voir api.py). Si vous adaptez ce composant a un autre modele de
# pergola Zhengte et que les commandes echouent silencieusement, verifiez en
# premier lieu que vous utilisez bien l'API v2.0, pas v1.0.
# ---------------------------------------------------------------------------

DP_ANGLE_ADJUST_ALL = "angle_adjust_all"  # rw, pilote les deux zones ensemble
DP_ANGLE_ADJUST_1 = "angle_adjust_1"  # rw, zone principale seule
DP_ANGLE_ADJUST_2 = "angle_adjust_2"  # rw, zone secondaire seule
DP_ANGLE_STATE_1 = "angle_state_1"  # ro, etat reel zone principale
DP_ANGLE_STATE_2 = "angle_state_2"  # ro, etat reel zone secondaire
DP_WORK_STATE = "work_state"  # ro, enum standby/opening/closing
DP_MODE = "mode"  # rw, enum mode_1/mode_2/all (non utilise, angle_adjust_all suffit)
DP_FAULT = "fault"  # ro, bitmap defauts moteur/LED

DP_SWITCH_LED = "switch_led"  # rw, bool
DP_WORK_MODE = "work_mode"  # rw, enum colour/scene
DP_COLOUR_DATA = "colour_data"  # rw, string hex 12 car: HHHH SSSS VVVV
DP_BRIGHT_VALUE = "bright_value"  # rw mais CONFIRME INERTE - ne pas utiliser
DP_SCENE_MODE = "dreamlight_scene_mode"  # rw, raw base64, format non documente

ANGLE_MIN = 0
ANGLE_MAX = 120
ANGLE_STEP = 5

# colour_data: H confirme SANS AUCUN EFFET visuel sur ce modele de LED
# (probablement mono-couleur/blanc reglable, reutilise le template DP
# generique RGB de Tuya sans l'implementer). Seul le bloc V (luminosite)
# a un effet reel confirme. On fige H et S a des valeurs neutres.
COLOUR_FIXED_HUE = 0
COLOUR_FIXED_SATURATION = 1000
COLOUR_VALUE_MAX = 1000

DEFAULT_SCAN_INTERVAL_SECONDS = 30
