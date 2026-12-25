// Un réglage du serveur d'essai (outils/serveur.sh) : env REGLAGE, « /lent?ms=5000&chemin=/users/restaurer », « /vite », « /avance?jours=3 »…
var r = http.get("http://127.0.0.1:8098" + encodeURI(REGLAGE).replace(/\^/g, "%5E"))
output.serveur = r.body
if (r.status !== 200) throw new Error('serveur : ' + r.status)
