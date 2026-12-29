def get_sources_data():
    # Une liste par culture : [nom, [[indicateur, valeur, sources], ...]]
    # sources = liste de tuples (nom, url) ; url vide = pas de lien
    sources = [
        ['Betterave sucrière', [
                ['Température de base', '5 °C', [
                    ('itbfr.org', 'https://www.itbfr.org/tous-les-articles/article/news/climat-et-risque-de-montees-a-graines-2026'),
                ]],
                ['GDD (degrés-jours)', '2400-2600 ~2500', [
                    ('cmgp-cas.com', 'https://cmgp-cas.com/cultures/grandes-cultures/betterave-sucriere/'),
                ]],
                ['Seuil de gel', '-4 °C', [
                    ('irbab-kbivb.be', 'https://www.irbab-kbivb.be/fr/refroidissement-et-gel-pensez-a-la-recolte-de-vos-betteraves-sucrieres/'),
                ]],
                ['Besoin en eau', '500-700 mm', [
                    ('dasaelfer.com', 'https://www.dasaelfer.com/fr/plantes%20industrielles/betterave'),
                ]],
                ['Température optimale minimale', '15 °C', [
                    ('FAO', 'https://www.fao.org/4/s8500f/s8500f0e.htm'),
                ]],
                ['Température optimale maximale', '20 °C', [
                    ('FAO', 'https://www.fao.org/4/s8500f/s8500f0e.htm'),
                ]],
                ['Seuil de stress thermique', '35 °C', [
                    ('opera-connaissances.chambres-agriculture.fr', 'https://opera-connaissances.chambres-agriculture.fr/doc_num.php?explnum_id=212010'),
                    ('sesvanderhave.com', 'https://www.sesvanderhave.com/fr/nos-recherches-et-innovations/tolérance-à-la-secheresse'),
                ]],
            ]],
        ['Blé tendre (hiver)', [
            ['Température de base', '0 °C', [
                ('ARVALIS', ''),
            ]],
            ['GDD (degrés-jours)', '1825-2800 ~2312', [
                ('ISAGRI', 'https://www.isagri.fr/ressources/articles/temps-thermique-lindicateur-clé-de-prévision-des-stades-de-culture'),
                ('Spotifarm', 'https://blog.spotifarm.fr/tour-de-plaine-spotifarm/somme-de-temperature-pourquoi-suivre-levolution-des-degres-jours'),
            ]],
            ['Seuil de gel', '-4 °C', [
                ('ARVALIS', 'https://fiches.arvalis-infos.fr/fiche_accident/fiches_accidents.php?mode=fa&type_cul=1&type_acc=5&id_acc=66'),
                ('Agriculteur Normand', 'https://www.agriculteur-normand.com/cereales-et-vague-de-froid'),
            ]],
            ['Besoin en eau', '350-500 mm', [
                ('Perspectives Agricoles', 'https://www.perspectives-agricoles.com/conduite-de-cultures/modelisation-des-besoins-en-eau-combien-consomment-les-cultures'),
                ('Elicit Plant', 'https://www.elicit-plant.com/fr/blog/stress-hydrique/assurer-les-besoins-en-eau-du-ble-tendre-dhiver-pour-maximiser-le-rendement/'),
            ]],
            ['Température optimale minimale', '12 °C', [
                ('FAO', 'https://www.fao.org/4/Y4011E/y4011e06.htm'),
            ]],
            ['Température optimale maximale', '20-25 °C', [
                ('FAO', 'https://www.fao.org/4/Y4011E/y4011e06.htm'),
            ]],
            ['Seuil de stress thermique', '25-30 °C', [
                ('ARVALIS', 'https://www.arvalis.fr/infos-techniques/quelles-consequences-des-temperatures-elevees-sur-le-remplissage-des-grains'),
                ('Bretagne Environnement (ORACLE 2021)', 'https://bretagne-environnement.fr/sites/default/files/imports/ORACLE_2021_toutes_fiches_OEB.pdf'),
                ('FAO', 'https://www.fao.org/4/Y4011E/y4011e06.htm'),
            ]],
        ]],
        ['Colza (hiver)', [
            ['Température de base', '5 °C', [
                ('terre-net.fr', 'https://www.terre-net.fr/colza/article/172919/quels-criteres-pour-conserver-un-colza-leve-tardivement-'),
            ]],
            ['GDD (degrés-jours)', '2300', [
                ('semae-pedagogie.org', 'https://www.semae-pedagogie.org/sujet/implantation-et-developpement/'),
            ]],
            ['Seuil de gel', '-5 °C', [
                ('Terres Inovia', 'https://www.terresinovia.fr/fr/informations-techniques/colza/accidents-climatiques-sur-colza-gelees-printanieres'),
            ]],
            ['Besoin en eau', '400-600 mm', [
                ('Terres Inovia', 'https://www.terresinovia.fr/fr/informations-techniques/colza/accidents-climatiques-sur-colza-le-manque-ou-lexces-deau'),
                ('yara.fr', 'https://www.yara.fr/fertilisation/solutions-pour-cultures/colza/agronomie-colza/'),
                ('lat-nitrogen.com', 'https://www.lat-nitrogen.com/fr/fr/crop/winter-rapeseed--15'),
            ]],
            ['Température optimale minimale', '12 °C', [
                ('yara.fr', 'https://www.yara.fr/fertilisation/solutions-pour-cultures/colza/agronomie-colza/'),
            ]],
            ['Température optimale maximale', '22 °C', [
                ('yara.fr', 'https://www.yara.fr/fertilisation/solutions-pour-cultures/colza/agronomie-colza/'),
            ]],
            ['Seuil de stress thermique', '25-29 °C', [
                ('carbone4.com', 'https://carbone4.com/fr/articles/analyse-resilience-culture-cloza'),
                ('climadiag-agriculture.fr', 'https://climadiag-agriculture.fr/static/Climadiag_Agriculture_Guide_Utilisateur_2024v1.pdf'),
            ]],
        ]],
        ['Maïs grain', [
            ['Température de base', '6 °C', [
                ('ARVALIS', ''),
            ]],
            ['GDD (degrés-jours)', '1600', [
                ('ARVALIS', ''),
            ]],
            ['Seuil de gel', '0 °C', [
                ('ARVALIS', 'https://fiches.arvalis-infos.fr/fiche_accident/fiches_accidents.php?mode=fa&type_cul=3&type_acc=5&id_acc=327'),
            ]],
            ['Besoin en eau', '520 mm', [
                ('HAL INRAE', 'https://hal.inrae.fr/hal-02643801v1/document'),
            ]],
            ['Température optimale minimale', '20 °C', [
                ('FAO', 'https://www.fao.org/4/s8500f/s8500f0e.htm'),
            ]],
            ['Température optimale maximale', '30 °C', [
                ('FAO', 'https://www.fao.org/4/s8500f/s8500f0e.htm'),
            ]],
            ['Seuil de stress thermique', '36 °C', [
                ('Terres Inovia', 'https://www.terresinovia.fr/sites/default/files/2026-01/ati-janvier-2026-sud-sans-pubs.pdf'),
            ]],
        ]],
        ['Olivier', [
            ['Température de base', '9-10 °C', [
                ('France Olive', 'https://www.franceolive.fr/categorie/connaissance-de-l-arbre/presentation-de-l-arbre'),
            ]],
            ['GDD (degrés-jours)', 'n.d', [
                ('Non défini : arbre pluriannuel, qui a besoin de froid en hiver (vernalisation)', ''),
            ]],
            ['Seuil de gel', '-8 °C', [
                ('France Olive', 'https://www.franceolive.fr/categorie/connaissance-de-l-arbre/presentation-de-l-arbre'),
            ]],
            ['Besoin en eau', '200-450 mm', [
                ('France Olive', 'https://www.franceolive.fr/categorie/connaissance-de-l-arbre/presentation-de-l-arbre'),
                ('olijfboom-shop.be', 'https://olijfboom-shop.be/fr/climat-ideal-oliviers/'),
            ]],
            ['Température optimale minimale', '21 °C', [
                ('olivarbo.fr', 'https://olivarbo.fr/stress-thermique-olivier/'),
                ('olijfboom-shop.be', 'https://olijfboom-shop.be/fr/climat-ideal-oliviers/'),
            ]],
            ['Température optimale maximale', '29 °C', [
                ('olivarbo.fr', 'https://olivarbo.fr/stress-thermique-olivier/'),
            ]],
            ['Seuil de stress thermique', '40 °C', [
                ('wikifarmer.com', 'https://wikifarmer.com/library/fr/article/comment-protéger-les-oliviers-de-la-chaleur-et-de-la-sécheresse-pendant-dété'),
                ('olivarbo.fr', 'https://olivarbo.fr/stress-thermique-olivier/'),
            ]],
        ]],
        ['Orge (hiver)', [
            ['Température de base', '0 °C', [
                ('ARVALIS', ''),
            ]],
            ['GDD (degrés-jours)', '2000', [
                ('Wikipédia', 'https://fr.wikipedia.org/wiki/Degré_jour_de_croissance#Exemples'),
            ]],
            ['Seuil de gel', '-5 °C', [
                ('ARVALIS', 'https://fiches.arvalis-infos.fr/fiche_accident/fiches_accidents.php?mode=fa&type_cul=12&type_acc=5&id_acc=488'),
                ('ARVALIS', 'https://www.arvalis.fr/infos-techniques/cereales-comment-diagnostiquer-deventuels-degats-de-gel'),
            ]],
            ['Besoin en eau', '400 mm', [
                ('ARVALIS', 'https://www.arvalis.fr/infos-techniques/irrigation-des-cereales-tout-va-dependre-de-levolution-du-climat'),
            ]],
            ['Température optimale minimale', '15 °C', [
                ('FAO', 'https://www.fao.org/4/s8500f/s8500f0e.htm'),
            ]],
            ['Température optimale maximale', '20 °C', [
                ('FAO', 'https://www.fao.org/4/s8500f/s8500f0e.htm'),
            ]],
            ['Seuil de stress thermique', '30 °C', [
                ('ARVALIS', 'https://www.arvalis.fr/infos-techniques/quelles-consequences-des-temperatures-elevees-sur-le-remplissage-des-grains'),
                ('semencesdefrance.com', 'https://www.semencesdefrance.com/actualite-semences-de-france/orge-dhiver-symptomes-visibles-suite-aux-temperatures-froides-de-fin-avril/'),
            ]],
        ]],
        ['Pomme de terre', [
            ['Température de base', '8 °C', [
                ('ARVALIS', 'https://www.arvalis.fr/infos-techniques/pomme-de-terre-les-bons-gestes-pour-preparer-et-planter'),
            ]],
            ['GDD (degrés-jours)', '1500', [
                ('Pas de source trouvée (issu de referentiel-cultures.csv)', ''),
            ]],
            ['Seuil de gel', '-2 °C', [
                ('plantdepommedeterre.org', 'https://www.plantdepommedeterre.org/maladie-ravageur/degats-lies-au-gel-ou-au-froid/'),
                ('plantes-jardins.fr', 'https://plantes-jardins.fr/feuille-de-pomme-de-terre-gelee-que-faire/'),
                ('planete-agrobio.com', 'https://www.planete-agrobio.com/culture-pommes-de-terre/'),
            ]],
            ['Besoin en eau', '500 mm', [
                ('Perspectives Agricoles', 'https://www.perspectives-agricoles.com/conduite-de-cultures/modelisation-des-besoins-en-eau-combien-consomment-les-cultures'),
            ]],
            ['Température optimale minimale', '15 °C', [
                ('FAO', 'https://www.fao.org/4/s8500f/s8500f0e.htm'),
            ]],
            ['Température optimale maximale', '20 °C', [
                ('FAO', 'https://www.fao.org/4/s8500f/s8500f0e.htm'),
            ]],
            ['Seuil de stress thermique', '28 °C', [
                ('ARVALIS', 'https://www.arvalis.fr/infos-techniques/canicule-de-mai-2026-quels-impacts-sur-la-croissance-et-le-developpement-des'),
            ]],
        ]],
        ['Soja', [
            ['Température de base', '10 °C', [
                ('Terres Inovia', 'https://www.terresinovia.fr/fr/actualites/implantation-du-soja-les-points-essentiels-pour-la-reussite-de-la-culture-dupliquer-1'),
            ]],
            ['GDD (degrés-jours)', '1500', [
                ('agriculture-jardinage36.com', 'https://agriculture-jardinage36.com/degre-jour-de-cultures-vegetales/'),
            ]],
            ['Seuil de gel', '0 °C', [
                ('agryco.com', 'https://www.agryco.com/blog/cultures/soja'),
            ]],
            ['Besoin en eau', '450 mm', [
                ('Terres Inovia', 'https://www.terresinovia.fr/fr/informations-techniques/soja/irriguer-pour-regulariser-le-rendement-et-la-teneur-en-proteines-un'),
            ]],
            ['Température optimale minimale', '25 °C', [
                ('FAO', 'https://www.fao.org/4/s8500f/s8500f0e.htm'),
            ]],
            ['Température optimale maximale', '30 °C', [
                ('FAO', 'https://www.fao.org/4/s8500f/s8500f0e.htm'),
            ]],
            ['Seuil de stress thermique', '38 °C', [
                ('entraid.com', 'https://www.entraid.com/articles/impact-chaleur-tournesol-soja-2025'),
                ('picturethisai.com', 'https://www.picturethisai.com/fr/care/temperature/Glycine_max.html'),
            ]],
        ]],
        ['Tournesol', [
            ['Température de base', '6 °C', [
                ('Terres Inovia', 'https://www.terresinovia.fr/fr/informations-techniques/tournesol/les-cles-de-la-conduite-du-tournesol-en-double-culture-derobe'),
                ('agribourgogne.fr', 'https://www.agribourgogne.fr/articles/les-7-regles-d-or-pour-reussir-les-semis-93358/'),
            ]],
            ['GDD (degrés-jours)', '1570', [
                ('Terres Inovia', 'https://www.terresinovia.fr/fr/informations-techniques/tournesol/les-cles-de-la-conduite-du-tournesol-en-double-culture-derobe'),
            ]],
            ['Seuil de gel', '-2 °C', [
                ('ARVALIS', 'https://fiches.arvalis-infos.fr/couverts/fiche_couvert.php?mode=fc&type_couv=pures&id_couvert=155'),
            ]],
            ['Besoin en eau', '550 mm', [
                ('HAL INRAE', 'https://hal.inrae.fr/hal-02643801v1/document'),
                ('Elicit Plant', 'https://www.elicit-plant.com/fr/blog/stress-hydrique/gerer-le-stress-hydrique-du-tournesol-pour-maximiser-le-rendement/'),
            ]],
            ['Température optimale minimale', '20 °C', [
                ('permapotes.com', 'https://www.permapotes.com/fr/plants/view/tournesol/calendar'),
                ('dasaelfer.com', 'https://www.dasaelfer.com/fr/plantes%20industrielles/tournesol'),
            ]],
            ['Température optimale maximale', '28 °C', [
                ('opera-connaissances.chambres-agriculture.fr', 'https://opera-connaissances.chambres-agriculture.fr/doc_num.php?explnum_id=220038'),
            ]],
            ['Seuil de stress thermique', '33-35 °C', [
                ('Terres Inovia', 'https://www.terresinovia.fr/fr/actualites/coup-de-chaud-sur-les-tournesols-floraison-en-zone-centre-et-ouest'),
                ('ragt-seeds.com', 'https://ragt-seeds.com/fr/tournesol-2026-comment-gerer-le-double-stress-thermique-et-hydrique-avant-la-floraison/'),
            ]],
        ]],
        ['Vigne', [
            ['Température de base', '10 °C', [
                ('vignevin.com', 'https://www.vignevin.com/article/comment-suivre-le-risque-gel/'),
            ]],
            ['GDD (degrés-jours)', '1200-1900 ~ 1550', [
                ('ISAGRI', 'https://www.isagri.fr/ressources/articles/temps-thermique-lindicateur-clé-de-prévision-des-stades-de-culture'),
            ]],
            ['Seuil de gel', '-2 °C', [
                ('vignevin.com', 'https://www.vignevin.com/article/comment-suivre-le-risque-gel/'),
            ]],
            ['Besoin en eau', '500 mm', [
                ('wikifarmer.com', 'https://wikifarmer.com/library/fr/article/irrigation-des-vignes-et-gestion-de-leau'),
            ]],
            ['Température optimale minimale', '25 °C', [
                ('HAL INRAE', 'https://hal.inrae.fr/hal-04612761v1/file/Vigne__vin_et_changement_climatique_ed1_v1.pdf'),
            ]],
            ['Température optimale maximale', '30 °C', [
                ('HAL INRAE', 'https://hal.inrae.fr/hal-04612761v1/file/Vigne__vin_et_changement_climatique_ed1_v1.pdf'),
            ]],
            ['Seuil de stress thermique', '35-42 °C', [
                ('Ephytia INRA', 'https://ephytia.inra.fr/fr/C/7064/Vigne-Rayonnement-solaire-et-chaleur'),
                ('les5duvin.wordpress.com', 'https://les5duvin.wordpress.com/2026/05/28/petit-thermometre-de-la-vigne-et-du-vin/'),
                ('picturethisai.com', 'https://www.picturethisai.com/fr/care/temperature/Vitis_vinifera.html'),
            ]],
        ]]
    ]
    return sources

def get_technologies_data():
    # Une technologie par ligne : (nom, url, description)
    return [
        ("AlwaysData", "https://www.alwaysdata.com/fr/",
         "Hébergeur web français sur lequel l'application est déployée."),
        ("Bootstrap 5", "https://getbootstrap.com/",
         "Framework CSS et JavaScript utilisé pour créer une interface responsive."),
        ("Flask", "https://flask.palletsprojects.com/en/stable/",
         "Micro-framework web Python qui gère les routes et les pages de l'application."),
        ("Open Meteo API", "https://open-meteo.com/",
         "API de données météo et climatiques. Les modèles climatiques utilisés sont MRI_AGCM3_2_S et EC_Earth3P_HR. (Creative Commons Attribution 4.0 International — CC BY 4.0)"),
        ("Python", "https://www.python.org/",
         "Langage de programmation utilisé pour le serveur et le traitement des données."),
        ("SQLAlchemy", "https://www.sqlalchemy.org/",
         "Bibliothèque Python permettant de communiquer avec la base de données."),
    ]