# Zhengte / Mirador Pergola — Home Assistant (via Tuya Cloud)

Intégration Home Assistant non-officielle pour les pergolas bioclimatiques
motorisées vendues sous les marques **Hespéride** (app **Mirador**,
`com.mirador.smart`) et plus largement fabriquées par **Zhejiang Zhengte
Co., Ltd.** (marque "Mirador Outdoor" aux US/Costco/Home Depot, produits
similaires vendus sous d'autres noms en Europe).

Testé sur une **Hespéride EVORA 4×3m électrique**. Devrait fonctionner sur
tout produit partageant le même `modelId` Tuya (`eostuw`) — à vérifier via
`Query Things Data Model` si vous avez un autre modèle (voir plus bas).

## Pourquoi cette intégration existe

Ces pergolas utilisent un module cellulaire (carte SIM) pour se connecter
au cloud Tuya — **pas de WiFi local**, donc `LocalTuya`/`tuya-local`
(intégrations locales classiques) ne fonctionnent pas : il n'y a
littéralement pas de réseau local à joindre.

L'intégration Tuya officielle de Home Assistant fonctionne côté connexion,
mais **mappe l'appareil en entité `fan` cassée** (catégorie Tuya mal
choisie par le fabricant pour ce type de produit — problème documenté et
non résolu : [home-assistant/core#152177](https://github.com/home-assistant/core/issues/152177)).

Cette intégration contourne les deux problèmes en parlant directement à
l'API Cloud Tuya avec les bons endpoints et les bons DP, et expose de
vraies entités `cover` (lames) et `light` (éclairage).

## Point technique important pour qui adapte ce code à un autre device

Ce device Tuya est catégorisé `zigbeecm` et **n'a pas de schéma
d'instructions "standard"** (`/v1.0/.../functions` renvoie vide). Ses DP
n'existent que dans le *Things Data Model* custom du fabricant.
Conséquence : **l'API v1.0 `/iot-03/devices/{id}/commands` rejette
systématiquement toute commande** avec l'erreur `2008 command or value
not support`, même sur des DP parfaitement valides.

Seule l'API **v2.0 "Send Property"** fonctionne :

```
GET  /v2.0/cloud/thing/{device_id}/shadow/properties          (lecture)
POST /v2.0/cloud/thing/{device_id}/shadow/properties/issue     (écriture)
```

Si vous adaptez ce composant et que vos commandes échouent silencieusement
avec `2008`, vérifiez en premier lieu que vous utilisez bien l'API v2.0.

## DP confirmés (modelId `eostuw`)

| code | rôle | type/plage | statut |
|---|---|---|---|
| `angle_adjust_all` | angle des lames, les deux zones ensemble | 0-120°, pas 5 | ✅ testé |
| `angle_adjust_1` / `angle_adjust_2` | zones individuelles | 0-120°, pas 5 | ✅ existe, non utilisé (all suffit) |
| `angle_state_1` / `angle_state_2` | lecture position réelle | 0-120° | ✅ testé |
| `mode` | sélecteur de zone (mode_1/mode_2/all) | enum | non nécessaire |
| `work_state` | standby/opening/closing | enum | disponible, non exposé |
| `switch_led` | éclairage ON/OFF | bool | ✅ testé |
| `colour_data` | couleur+luminosité, 12 car. hex `HHHH SSSS VVVV` | string | ✅ testé — H/S/V vont tous de 0 à 1000 (pas de 10), pas 0-360 comme l'indiquait la description générique Tuya du modèle |
| `bright_value` | DP standard Tuya luminosité | 10-1000 | ❌ **confirmé inerte**, ignoré |
| `dreamlight_scene_mode` | scènes/animations préréglées | raw base64 | format binaire non documenté — voir section Scènes ci-dessous |
| `reset` / `stop_reset` | calibration moteur | bool | non exposé (pas un usage courant) |

Pas de support "stop" en cours de course : aucun DP de ce type n'existe
dans le modèle du fabricant (seul `stop_reset` existe et concerne
uniquement la calibration).

## Contenu de ce repo

Ce repo contient **deux choses distinctes** à installer séparément dans HACS :

1. **L'intégration** (`custom_components/zhengte_pergola/`) — la connexion cloud Tuya, les entités `cover` et `light`
2. **La carte Lovelace** (`pergola-light-card.js`) — une carte de dashboard personnalisée (titre/sous-titre, barre de luminosité, boutons couleur/scène) pour afficher l'entité `light` de façon plus riche qu'une tuile standard

## Installation via HACS

Comme ce repo sert les deux usages, il faut l'ajouter **deux fois** dans HACS — une fois par catégorie :

### 1. L'intégration

1. HACS → Intégrations → ⋮ → Dépôts personnalisés
2. URL de ce repo, catégorie **Integration**
3. Installer "Zhengte/Mirador Pergola (Tuya Cloud)"
4. Redémarrer Home Assistant
5. Paramètres → Appareils et services → Ajouter une intégration → chercher "Zhengte" ou "Mirador"

### 2. La carte Lovelace

1. HACS → Frontend → ⋮ → Dépôts personnalisés
2. La **même URL** de ce repo, catégorie **Dashboard**
3. Installer "Pergola Light Card"
4. La ressource Lovelace s'ajoute automatiquement (sinon : Paramètres → Tableaux de bord → ⋮ → Ressources → vérifier `/hacsfiles/ha-zhengte-pergola/pergola-light-card.js`)
5. Rafraîchir le navigateur (Ctrl+Shift+R)

### Utilisation de la carte

```yaml
type: custom:pergola-light-card
entity: light.pergola_eclairage
```

## Configuration requise

Le config flow demande :

- **Access ID** et **Access Secret** — depuis un projet Tuya IoT Platform (Cloud > Development > Overview). Le projet doit avoir votre app Tuya/Mirador liée (Devices > Link App Account) pour que le device soit visible.
- **Data Center** — région de votre compte Tuya (EU pour la France).
- **Device ID** — visible dans Tuya IoT Platform > Cloud > Devices, ou dans l'app Mirador.

## Limitations connues

- Pas de contrôle "stop" en cours de mouvement des lames (absent du modèle fabricant).
- Zones "principale"/"secondaire" pilotées uniquement ensemble (`angle_adjust_all`) — pas d'entité séparée par zone pour l'instant.
- Scènes lumineuses (`dreamlight_scene_mode`) non exposées : le format binaire n'est pas documenté publiquement. Possible de les capturer manuellement (script à écrire dans `/tools`, cf. issues) en sélectionnant chaque scène dans l'app puis en lisant la valeur brute renvoyée par `shadow/properties`.
- Testé sur un seul modèle physique (EVORA). Si votre pergola a un `modelId` différent (vérifiable via `Query Things Data Model`, `GET /v2.0/cloud/thing/{device_id}/model`), les DP peuvent différer — ouvrez une issue avec le JSON du modèle.

## Licence

MIT.
Tom Gillier
