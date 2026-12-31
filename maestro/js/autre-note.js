// Un autre jardinier passe avant : la note qui contient NOTE est corrigée en TEXTE par le serveur, dans le jardin du
// compte de test (EMAIL, MOT_DE_PASSE), pendant que l'appli la montre encore. Rien n'est publié.
var API = 'https://admin.hortenia.com'
var type = { 'Content-Type': 'application/json' }
var u = json(http.post(API + '/users/login', { headers: type, body: JSON.stringify({ email: EMAIL.toLowerCase(), password: MOT_DE_PASSE }) }).body)
if (!u.token) throw new Error('autre-note : connexion refusée')
var h = { Authorization: 'Bearer ' + u.token, 'Content-Type': 'application/json' }
var l = json(http.get(API + '/jardins/get?id=' + u.user._id, { headers: h }).body)
var jardins = Array.isArray(l) ? l : (l.jardins || l.data || [])
var fait = null
for (var i = 0; i < jardins.length && !fait; i++) {
  var plantes = jardins[i].plantes || []
  for (var k = 0; k < plantes.length && !fait; k++) {
    var notes = plantes[k].notes || []
    for (var n = 0; n < notes.length && !fait; n++) {
      if (String(notes[n].text).indexOf(NOTE) < 0) continue
      var p = plantes[k]
      var id = p.id_plante && p.id_plante._id ? p.id_plante._id : p.id_plante
      var r = http.post(API + '/jardins/editNote', { headers: h, body: JSON.stringify({ jardinId: String(jardins[i]._id), id_plante: String(id), note: { text: notes[n].text, date: notes[n].date }, text: TEXTE }) })
      if (r.status == 404) { fait = '404'; continue } // serveur d'avant la 2.1
      if (r.status >= 300) throw new Error('autre-note : ' + r.status)
      fait = r.status + ''
    }
  }
}
if (!fait) throw new Error('autre-note : note introuvable')
output.note = fait
