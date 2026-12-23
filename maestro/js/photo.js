// Ajoute media/pousses.jpg au journal d'une plante du compte de test (EMAIL, MOT_DE_PASSE), dans son propre jardin,
// comme le fait l'appli. Rien n'est publié. NOTE : bout d'une note déjà écrite sur la plante voulue.
var API = 'https://admin.hortenia.com'
var u = json(http.post(API + '/users/login', { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: EMAIL.toLowerCase(), password: MOT_DE_PASSE }) }).body)
if (!u.token) throw new Error('photo : connexion refusée')
var h = { Authorization: 'Bearer ' + u.token }
var l = json(http.get(API + '/jardins/get?id=' + u.user._id, { headers: h }).body)
var jardins = Array.isArray(l) ? l : (l.jardins || l.data || [])
var fait = null
for (var i = 0; i < jardins.length && !fait; i++) {
  var texte = JSON.stringify(Object.keys(jardins[i]))
  var plantes = jardins[i].plantes || jardins[i].Plantes || jardins[i].plantes_id || []
  for (var k = 0; k < plantes.length; k++) {
    var p = plantes[k]
    if (JSON.stringify(p).indexOf(NOTE) < 0) continue
    var id = p.id_plante && p.id_plante._id ? p.id_plante._id : (p.id_plante || p.id || p._id)
    var r = http.post(API + '/jardins/plantPhoto', { headers: h, multipartForm: { jardinId: String(jardins[i]._id), id_plante: String(id), photo: { filePath: '../media/pousses.jpg', mediaType: 'image/jpeg' } } })
    fait = r.status + ''
    if (r.status >= 300) throw new Error('photo : ' + r.status)
    break
  }
  if (!fait) console.log('photo : clés ' + texte + ' plantes ' + plantes.length)
}
if (!fait) throw new Error('photo : plante introuvable')
output.photo = fait
