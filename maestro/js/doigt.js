// Un geste d'AXe (outils/ios/doigt.py), demandé par le parcours : env GESTE, « /dessin?forme=tour&nom=x ».
// EXIGE "non" : l'échec est noté dans le journal, le parcours continue.
var r = json(http.get("http://127.0.0.1:8765" + encodeURI(GESTE).replace(/\^/g, "%5E")).body)
output.doigt = r
if (!r.ok && (typeof EXIGE === 'undefined' || EXIGE !== 'non')) {
  throw new Error('doigt : ' + (r.erreur || JSON.stringify(r)))
}
