// Cherche, pour le jardin du compte de ce passage, le premier jour où Vera propose le geste CLE ; lecture seule. output.avance : heures à avancer.
var API = 'https://admin.hortenia.com'
if (!/^success\+maestro-[a-z]+-\d+(-\w+)?@simulator\.amazonses\.com$/i.test(EMAIL)) throw new Error('jour : pas un compte de ce passage')
var u = json(http.post(API + '/users/login', { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: EMAIL.toLowerCase(), password: MOT_DE_PASSE }) }).body)
var h = { Authorization: 'Bearer ' + u.token }
var l = json(http.get(API + '/jardins/get?id=' + u.user._id, { headers: h }).body)
var j = (Array.isArray(l) ? l : (l.jardins || l.data || []))[0]
var trouve = -1
for (var i = 0; i < 28 && trouve < 0; i++) {
  var d = new Date(Date.now() + i * 86400000).toISOString().slice(0, 10)
  var r = json(http.get(API + '/jardins/' + j._id + '/gestes-du-jour?jour=' + d, { headers: h }).body)
  var cles = (r.gestes || []).map(function (g) { return g.cle })
  console.log(d + ' : ' + cles.join(', '))
  if (cles.indexOf(CLE) >= 0) trouve = i
}
if (trouve < 0) throw new Error('jour : ' + CLE + ' jamais proposé')
output.avance = String(24 * trouve)
