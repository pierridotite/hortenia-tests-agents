// Ajoute au jardin du compte créé par ce passage (EMAIL, MOT_DE_PASSE) les gestes demandés (QUOI : photo, note), pour aujourd'hui,
// tels que le planning les écrit. Jamais un autre compte.
var API = 'https://admin.hortenia.com'
if (!/^success\+maestro-[a-z]+-\d+(-\w+)?@simulator\.amazonses\.com$/i.test(EMAIL)) throw new Error('gestes : pas un compte de ce passage')
var u = json(http.post(API + '/users/login', { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: EMAIL.toLowerCase(), password: MOT_DE_PASSE }) }).body)
if (!u.token) throw new Error('gestes : connexion refusée')
var h = { Authorization: 'Bearer ' + u.token, 'Content-Type': 'application/json' }
var l = json(http.get(API + '/jardins/get?id=' + u.user._id, { headers: h }).body)
var jardin = (Array.isArray(l) ? l : (l.jardins || l.data || []))[0]
var d = new Date(), deux = function (n) { return (n < 10 ? '0' : '') + n }
var jour = d.getFullYear() + '-' + deux(d.getMonth() + 1) + '-' + deux(d.getDate())
var T = {
  photo: ['jour:f:s:photo', 'Prendre la photo du mois', "Toujours du même endroit. Dans un an, vous n'en reviendrez pas."],
  note: ['jour:c:s:carnet', "Noter l'année du jardin", 'Ce qui a bien poussé, ce qui a raté, et où. Trois lignes ce soir vous feront gagner une saison.']
}
var tasks = (jardin.tasks || []).slice()
QUOI.split(',').forEach(function (q, i) {
  tasks.push({ id: 'gj-' + (d.getTime() + i), type: 'custom', title: T[q][1], description: T[q][2], date: jour, time: '08:0' + i, completed: false, plants: [], origine: 'hortenia', geste: T[q][0], createdAt: d.toISOString() })
})
var r = http.post(API + '/jardins/saveTasks', { headers: h, body: JSON.stringify({ jardinId: jardin._id, tasks: tasks }) })
if (r.status >= 300) throw new Error('gestes : ' + r.status + ' ' + r.body.slice(0, 200))
var apres = json(r.body).tasks || []
output.gestes = apres.filter(function (t) { return /^jour:(f:s:photo|c:s:carnet)$/.test(t.geste || '') }).length
console.log('gestes : ' + r.status + ', présents ' + output.gestes + ' sur ' + apres.length)
if (!output.gestes) throw new Error('gestes : aucun gardé')
