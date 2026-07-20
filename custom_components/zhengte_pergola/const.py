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

# colour_data: 12 caracteres hex = HHHH SSSS VVVV.
# H: 0-1000 (axe horizontal du selecteur app) - confirme SANS AUCUN EFFET
#    visuel sur le modele de LED de test (mono-couleur/blanc reglable qui
#    reutilise le template DP generique RGB de Tuya). Expose quand meme en
#    HS color pour les variantes de ce produit qui auraient une vraie LED
#    RGB - a verifier au cas par cas.
# S: 0-1000 (axe vertical du selecteur app) - effet visuel non confirme
#    isolement, expose par coherence avec le picker de l'app.
# V: 0-1000 - luminosite reelle, confirme fonctionnel.
COLOUR_VALUE_MAX = 1000
COLOUR_HUE_MAX = 1000  # PAS 360: confirme empiriquement que ce device utilise
                        # une echelle 0-1000 sur l'axe H, pas la convention HSV standard 0-360
COLOUR_SATURATION_MAX = 1000

DEFAULT_SCAN_INTERVAL_SECONDS = 30
CONF_SCENES = "scenes"  # reserve pour une future gestion de scenes custom via l'UI

# Scenes capturees le 20/07/2026 en selectionnant chaque preset dans l'app
# Mirador puis en lisant la valeur brute renvoyee par le device (format
# binaire dreamlight_scene_mode non documente publiquement - capture
# directe, pas de decodage). Devrait fonctionner sur tout appareil partageant
# le meme modelId Tuya ("eostuw"); si vos scenes different, recapturez-les
# avec le script capture_scenes.py du repo (dossier /tools).
SCENES: dict[str, str] = {
    "Port Fleuri": "AQEAZGTAAABkATheATheASk6ASk6AQ9RAQ9RAT1kAT1kAANdAANdACddACddACddAS1VAS1V",
    "Fleurs de lotus": "AQIAZGTAAABkAFRkAFRkAGFkAGFkAJJkAJJkALdeALdeAS4tAS4tARdIARdIAUVUAUVUAUVU",
    "Bleu Islandais": "AQMKUlLgAABkAMFhALQwALVSAMRj",
    "Les vagues des saules": "AQQAZGTAAABkAF5QAF5QAF5QAJ1fAJ1fAJ1fAKxTAKxTAKxTAJRkAJRkAJRkAMtbAMtbAMtb",
    "Glacier Express": "AQUKZGRgAABkAJJfAMZg",
    "Mer de nuages": "AQYDXl5gAABkADgvAB5cANVFARpk",
    "Feux d'artifice en mer": "AQcCUVGAAABkAL9fAQBZAURgAAFk",
    "Feuille d'érable": "AQgAVFTAAABkAB9kAB9kAB9kAB9kABhkABhkABhkABhkAClkAClkAClkAClkABRkABRkABRk",
}
