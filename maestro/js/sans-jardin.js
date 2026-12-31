// Le compte de test créé par ce passage (EMAIL, MOT_DE_PASSE) perd son seul jardin, créé lui aussi par ce passage :
// l'appli refuse de supprimer le dernier. Jamais un autre compte.
var API = 'https://admin.hortenia.com'
if (!/^success\+maestro-[a-z]+-\d+(-\w+)?@simulator\.amazonses\.com$/i.test(EMAIL)) throw new Error('sans-jardin : pas un compte de ce passage')
var u = json(http.post(API + '/users/login', { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: EMAIL.toLowerCase(), password: MOT_DE_PASSE }) }).body)
if (!u.token) throw new Error('sans-jardin : connexion refusée')
var h = { Authorization: 'Bearer ' + u.token }
var lire = function () { var l = json(http.get(API + '/jardins/get?id=' + u.user._id, { headers: h }).body); return Array.isArray(l) ? l : (l.jardins || l.data || []) }
var jardins = lire()
if (jardins.length !== 1) throw new Error('sans-jardin : ' + jardins.length + ' jardins, un seul attendu')
var r = http.delete(API + '/jardins/delete?id=' + jardins[0]._id, { headers: h })
output.reste = lire().length
console.log('sans-jardin : ' + r.status + ', reste ' + output.reste)
if (output.reste) throw new Error('sans-jardin : ' + r.status + ', reste ' + output.reste)
