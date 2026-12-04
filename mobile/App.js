
import AgriculturalMap from "./components/AgriculturalMap";
import AccountPanel from "./components/AccountPanel";
import React, { useState, useEffect } from "react";

import {
  View, Text, TextInput, TouchableOpacity,
  ScrollView, Image, ImageBackground,
  StyleSheet, ActivityIndicator, Platform,
  SafeAreaView
} from "react-native";

import { Picker } from "@react-native-picker/picker";

const API = "http://127.0.0.1:8000/api/mobile";

const photos = [
  require("./assets/agriculture/agriculture.jpg"),
  require("./assets/agriculture/cereals.jpg"),
  require("./assets/agriculture/orchard.jpg"),
  require("./assets/agriculture/oilseeds.jpg")
];

const crops = {
  soft_wheat: "Blé tendre",
  durum_wheat: "Blé dur",
  barley: "Orge",
  maize: "Maïs",
  sugar_beet: "Betterave sucrière",
  sugar_cane: "Canne à sucre",
  sunflower: "Tournesol",
  lentil: "Lentille",
  chickpea: "Pois chiche",
  olive: "Olive",
  faba_bean: "Fève",
  rapeseed: "Colza"
};

function label(value) {
  return crops[value] || String(value).replaceAll("_", " ");
}

export default function App() {

  const [token, setToken] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");

  const [register, setRegister] = useState(false);
  const [screen, setScreen] = useState("home");
  const [photo, setPhoto] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [regions, setRegions] = useState([]);
  const [provinces, setProvinces] = useState([]);
  const [cultures, setCultures] = useState([]);
  const [years, setYears] = useState([]);

  const [region, setRegion] = useState("");
  const [province, setProvince] = useState("");
  const [crop, setCrop] = useState("");
  const [year, setYear] = useState("");
  const [area, setArea] = useState("");

  const [result, setResult] = useState(null);
  const [details, setDetails] = useState(null);

  useEffect(() => {
    let active = true;
    setDetails(null);

    if (token && result?.id) {
      request(`predictions/${result.id}`)
        .then(data => {
          if (active) setDetails(data);
        })
        .catch(() => {
          if (active) setDetails(null);
        });
    }

    return () => { active = false; };
  }, [token, result?.id]);

  const [history, setHistory] = useState([]);

  useEffect(() => {
    const timer = setInterval(() => {
      setPhoto(p => (p + 1) % photos.length);
    }, 5000);

    return () => clearInterval(timer);
  }, []);

  async function request(path, method = "GET", body) {

    const response = await fetch(`${API}/${path}/`, {
      method,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Token ${token}` } : {})
      },
      ...(body ? { body: JSON.stringify(body) } : {})
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(
        data.error ||
        (data.errors ? Object.values(data.errors).flat().join(" ") : null) ||
        data.detail ||
        "Une erreur est survenue."
      );
    }

    return data;
  }

  async function authenticate() {

    setError("");
    setLoading(true);

    try {

      if (register && password !== confirmation) {
        throw new Error("Les mots de passe sont différents.");
      }

      const data = await request(
        register ? "register" : "login",
        "POST",
        register
          ? {
              username,
              password1: password,
              password2: confirmation
            }
          : { username, password }
      );

      setToken(data.token);
      setUsername(data.username);
      setPassword("");
      setConfirmation("");
      setScreen("home");

    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  function useOptions(resource, params, enabled, setter) {

    const query = new URLSearchParams(params).toString();

    useEffect(() => {

      let active = true;

      setter([]);

      if (token && enabled) {
        fetch(`${API}/options/${resource}/?${query}`, {
          headers: { Authorization: `Token ${token}` }
        })
          .then(response => {
            if (!response.ok) throw new Error("Service indisponible");
            return response.json();
          })
          .then(data => {
            if (active) setter(data);
          })
          .catch(() => {
            if (active) setError("Impossible de charger les options.");
          });
      }

      return () => { active = false; };

    }, [token, query, enabled]);
  }

  useOptions("regions", {}, true, setRegions);

  useOptions(
    "provinces", { region },
    Boolean(region), setProvinces
  );

  useOptions(
    "crops", { region, province },
    Boolean(region && province), setCultures
  );

  useOptions(
    "years", { region, province, crop },
    Boolean(region && province && crop), setYears
  );

  async function predict() {

    setError("");

    const hectares = Number(area.replace(",", "."));

    if (!region || !province || !crop || !year ||
        !Number.isFinite(hectares) || hectares <= 0) {
      setError("Veuillez compléter correctement le formulaire.");
      return;
    }

    setLoading(true);

    try {

      const data = await request("predict", "POST", {
        region,
        province,
        crop,
        climate_reference_year: Number(year),
        area_ha: hectares
      });

      setResult(data);
      setScreen("result");

    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function openHistory() {

    setError("");
    setLoading(true);

    try {
      const data = await request("history");
      setHistory(data);
      setScreen("history");
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function logout() {

    try {
      await request("logout", "POST");

      setToken("");
      setUsername("");
      setPassword("");
      setConfirmation("");
      setHistory([]);
      setResult(null);
      setRegion("");
      setProvince("");
      setCrop("");
      setYear("");
      setArea("");
      setError("");
      setRegister(false);

    } catch (e) {
      setError("Déconnexion impossible. Réessayez.");
    }
  }

  function navigate(page) {
    setError("");
    setScreen(page);
  }

  function button(title, action, disabled = false) {
    return (
      <TouchableOpacity
        style={[s.button, disabled && { opacity: 0.5 }]}
        onPress={action}
        disabled={disabled}>
        <Text style={s.buttonText}>{title}</Text>
      </TouchableOpacity>
    );
  }

  function select(title, value, items, change) {
    return (
      <View style={s.field}>
        <Text style={s.label}>{title}</Text>
        <View style={s.select}>
          <Picker
            selectedValue={value}
            onValueChange={change}
            enabled={items.length > 0}>
            <Picker.Item label="Sélectionner" value="" />
            {items.map(item => (
              <Picker.Item
                key={String(item)}
                label={label(item)}
                value={String(item)}
              />
            ))}
          </Picker>
        </View>
      </View>
    );
  }

  function cultureCard(image, title, description) {
    return (
      <View style={s.card}>
        <Image source={image} style={s.cardImage} />
        <View style={s.cardBody}>
          <Text style={s.cardTitle}>{title}</Text>
          <Text style={s.paragraph}>{description}</Text>
        </View>
      </View>
    );
  }

  function resultCard(title, value, unit) {
    return (
      <View style={s.resultCard}>
        <Text style={s.label}>{title}</Text>
        <Text style={s.resultValue}>
          {Number(value).toFixed(2)} {unit}
        </Text>
      </View>
    );
  }

  if (!token) {

    return (
      <ImageBackground source={photos[0]} style={s.background}>
        <ScrollView contentContainerStyle={s.authContainer}>
          <View style={s.authCard}>

            <Text style={s.brand}>AGRI-PREDICT</Text>
            <Text style={s.country}>MOROCCO</Text>

            <Text style={s.heading}>
              {register ? "Créer un compte" : "Bienvenue"}
            </Text>

            <Text style={s.paragraph}>
              Votre espace agricole personnel.
            </Text>

            <Text style={s.label}>Identifiant</Text>
            <TextInput
              style={s.input}
              value={username}
              autoCapitalize="none"
              onChangeText={setUsername}
              placeholder="Votre identifiant"
            />

            <Text style={s.label}>Mot de passe</Text>
            <TextInput
              style={s.input}
              value={password}
              secureTextEntry
              onChangeText={setPassword}
              placeholder="Votre mot de passe"
            />

            {register && (
              <>
                <Text style={s.label}>Confirmation</Text>
                <TextInput
                  style={s.input}
                  value={confirmation}
                  secureTextEntry
                  onChangeText={setConfirmation}
                  placeholder="Confirmer le mot de passe"
                />
              </>
            )}

            {!!error && <Text style={s.error}>{error}</Text>}

            {button(
              loading ? "Chargement..." :
              register ? "S'inscrire" : "Se connecter",
              authenticate,
              loading
            )}

            <TouchableOpacity onPress={() => {
              setRegister(!register);
              setError("");
            }}>
              <Text style={s.link}>
                {register
                  ? "Déjà inscrit ? Se connecter"
                  : "Créer un compte agriculteur"}
              </Text>
            </TouchableOpacity>

          </View>

          <Text style={s.slogan}>
            Cultiver aujourd'hui. Préparer demain.
          </Text>

        </ScrollView>
      </ImageBackground>
    );
  }

  return (
    <SafeAreaView style={s.container}>

      <View style={s.header}>
        <View>
          <Text style={s.headerBrand}>AGRI-PREDICT</Text>
          <Text style={s.countryLight}>MOROCCO</Text>
        </View>
        <TouchableOpacity onPress={() => navigate("profile")}>
          <Text style={s.avatar}>
            {username.charAt(0).toUpperCase()}
          </Text>
        </TouchableOpacity>
      </View>

      <ScrollView contentContainerStyle={s.content}>

        {!!error && <Text style={s.error}>{error}</Text>}
        {loading && <ActivityIndicator color="#244B35" />}

        {screen === "home" && (
          <>
            <ImageBackground
              source={photos[photo]}
              style={s.hero}
              imageStyle={{ borderRadius: 12 }}>

              <View style={s.heroOverlay}>
                <Text style={s.heroLabel}>AGRICULTURE MAROCAINE</Text>
                <Text style={s.heroTitle}>
                  La terre d'aujourd'hui, les récoltes de demain.
                </Text>
                {button("Estimer ma production", () => navigate("predict"))}
              </View>

            </ImageBackground>

            <Text style={s.heading}>Notre agriculture</Text>

            <Text style={s.paragraph}>
              Des plaines du Gharb aux territoires du Souss,
              le Maroc offre une grande diversité agricole.
            </Text>

            {cultureCard(
              photos[1],
              "Les céréales",
              "Le blé et l'orge occupent une place importante dans notre agriculture."
            )}

            {cultureCard(
              photos[2],
              "L'arboriculture fruitière",
              "Les vergers et les plantations fruitières enrichissent les paysages agricoles marocains."
            )}

            {cultureCard(
              photos[3],
              "Les oléagineux",
              "Le tournesol contribue à la diversification des productions."
            )}
          <AgriculturalMap />
</>
        )}

        {screen === "predict" && (
          <>
            <Text style={s.heading}>Nouvelle estimation</Text>

            <View style={s.formCard}>

              {select("Région", region, regions, value => {
                setRegion(value);
                setProvince("");
                setCrop("");
                setYear("");
                setProvinces([]);
                setCultures([]);
                setYears([]);
              })}

              {select("Province", province, provinces, value => {
                setProvince(value);
                setCrop("");
                setYear("");
                setCultures([]);
                setYears([]);
              })}

              {select("Culture", crop, cultures, value => {
                setCrop(value);
                setYear("");
                setYears([]);
              })}

              {select("Année climatique de référence", year, years, setYear)}

              <Text style={s.label}>Superficie en hectares</Text>

              <TextInput
                style={s.input}
                value={area}
                onChangeText={setArea}
                keyboardType="decimal-pad"
                placeholder="Exemple : 10"
              />

              <Text style={s.notice}>
                Sélectionnez une campagne climatique historique.
                Cette estimation ne constitue pas une prévision
                météorologique future.
              </Text>

              {button(
                loading ? "Calcul en cours..." : "Calculer mon rendement",
                predict,
                loading
              )}

            </View>
          </>
        )}

        {screen === "result" && result && (
          <>
            <Text style={s.heading}>Votre estimation</Text>

            <Text style={s.paragraph}>
              {label(result.crop)} - {label(result.province)}
            </Text>

            <Text style={s.paragraph}>
              {result.region} - {result.climate_reference_year}
            </Text>

            <View style={s.mainResult}>
              <Text style={{ color: "#DCE5D3" }}>Rendement estimé</Text>
              <Text style={s.mainValue}>
                {Number(result.predicted_yield_t_ha).toFixed(3)} t/ha
              </Text>
            </View>

            {resultCard(
              "Production totale",
              result.estimated_production_t,
              "tonnes"
            )}

            {resultCard(
              "Superficie agricole",
              result.area_ha,
              "ha"
            )}

            <Text style={s.notice}>
              Estimation fondée sur un scénario climatique historique.
              La récolte réelle peut varier selon les conditions
              et les pratiques agricoles.
            </Text>

            
            {details?.location && (
              <AgriculturalMap
                location={details.location}
                province={result.province}
              />
            )}

            {details?.climate && (
              <>
                <Text style={s.heading}>Conditions climatiques</Text>

                {resultCard(
                  "Precipitations",
                  details.climate.rainfall,
                  "mm"
                )}

                {resultCard(
                  "Temperature moyenne",
                  details.climate.temperature,
                  "C"
                )}

                {resultCard(
                  "Humidite moyenne",
                  details.climate.humidity,
                  "%"
                )}
              </>
            )}

            {button("Nouvelle estimation", () => navigate("predict"))}

            {button("Consulter mon historique", openHistory)}

          </>
        )}

        {screen === "history" && (
          <>
            <Text style={s.heading}>Mes estimations</Text>

            {history.length === 0 && (
              <Text style={s.paragraph}>
                Aucune estimation enregistrée.
              </Text>
            )}

            {history.map(item => (
              <TouchableOpacity
                key={item.id}
                style={s.resultCard}
                onPress={() => {
                  setResult(item);
                  navigate("result");
                }}>

                <Text style={s.cardTitle}>{label(item.crop)}</Text>

                <Text style={s.paragraph}>
                  {label(item.province)} - {item.climate_reference_year}
                </Text>

                <Text style={s.resultValue}>
                  {Number(item.predicted_yield_t_ha).toFixed(3)} t/ha
                </Text>

                <Text style={s.paragraph}>
                  Production : {Number(item.estimated_production_t).toFixed(2)} t
                </Text>

              </TouchableOpacity>
            ))}
          </>
        )}

        
        {screen === "profile" && (
          <>
            <Text style={s.heading}>Mon compte</Text>

            <AccountPanel
              request={request}
              logout={logout}
              onPasswordChanged={() => {
                setToken("");
                setPassword("");
                setConfirmation("");
                setHistory([]);
                setResult(null);
                setError("Mot de passe modifie. Reconnectez-vous.");
              }}
            />
          </>
        )}

      </ScrollView>

      <View style={s.navigation}>
        {[
          ["home", "Accueil"],
          ["predict", "Estimer"],
          ["history", "Historique"],
          ["profile", "Compte"]
        ].map(([key, title]) => (
          <TouchableOpacity
            key={key}
            style={s.navItem}
            onPress={() => key === "history" ? openHistory() : navigate(key)}>

            <View style={[
              s.navIndicator,
              screen === key && { backgroundColor: "#244B35" }
            ]} />

            <Text style={[
              s.navText,
              screen === key && { color: "#244B35", fontWeight: "700" }
            ]}>
              {title}
            </Text>

          </TouchableOpacity>
        ))}
      </View>

    </SafeAreaView>
  );
}

const s = StyleSheet.create({

  container: {
    flex: 1,
    backgroundColor: "#F5F4EE"
  },

  background: { flex: 1 },

  authContainer: {
    flexGrow: 1,
    padding: 24,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "rgba(20,45,30,0.25)"
  },

  authCard: {
    width: "100%",
    maxWidth: 410,
    backgroundColor: "rgba(255,255,255,0.94)",
    padding: 28,
    borderRadius: 18,
    elevation: 8,
    shadowColor: "#183825",
    shadowOpacity: 0.15,
    shadowRadius: 20
  },

  brand: {
    color: "#244B35",
    fontSize: 25,
    fontWeight: "800",
    textAlign: "center"
  },

  country: {
    color: "#81945C",
    letterSpacing: 5,
    fontSize: 10,
    textAlign: "center",
    marginBottom: 20
  },

  heading: {
    fontSize: 27,
    fontWeight: "600",
    color: "#26332B",
    marginVertical: 18
  },

  paragraph: {
    color: "#68756B",
    lineHeight: 23,
    fontSize: 14,
    marginBottom: 14
  },

  label: {
    fontSize: 13,
    color: "#52664E",
    fontWeight: "600",
    marginBottom: 8
  },

  input: {
    borderWidth: 1,
    borderColor: "#D9E1D4",
    backgroundColor: "#FFFFFF",
    borderRadius: 8,
    padding: 14,
    fontSize: 15,
    marginBottom: 18,
    color: "#26332B"
  },

  button: {
    backgroundColor: "#244B35",
    borderRadius: 8,
    padding: 15,
    alignItems: "center",
    marginVertical: 8
  },

  buttonText: {
    color: "#FFFFFF",
    fontSize: 14,
    fontWeight: "600"
  },

  link: {
    color: "#244B35",
    textAlign: "center",
    paddingTop: 20
  },

  slogan: {
    color: "white",
    fontSize: 20,
    fontWeight: "600",
    textAlign: "center",
    marginTop: 25
  },

  header: {
    backgroundColor: "#244B35",
    padding: 20,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between"
  },

  headerBrand: {
    color: "white",
    fontWeight: "800",
    fontSize: 18
  },

  countryLight: {
    color: "#DCE5D3",
    fontSize: 9,
    letterSpacing: 4
  },

  avatar: {
    backgroundColor: "#DFE8D6",
    borderRadius: 22,
    width: 42,
    height: 42,
    lineHeight: 42,
    textAlign: "center",
    color: "#244B35",
    fontWeight: "700",
    fontSize: 18
  },

  content: {
    padding: 18,
    width: "100%",
    maxWidth: 850,
    alignSelf: "center"
  },

  hero: {
    height: 300,
    overflow: "hidden",
    borderRadius: 12
  },

  heroOverlay: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: "rgba(20,45,30,0.48)",
    padding: 23
  },

  heroLabel: {
    color: "#DCE5D3",
    letterSpacing: 2,
    fontSize: 10
  },

  heroTitle: {
    color: "white",
    fontFamily: Platform.OS === "ios" ? "Georgia" : "serif",
    fontSize: 29,
    marginVertical: 15
  },

  card: {
    backgroundColor: "white",
    borderRadius: 10,
    overflow: "hidden",
    borderWidth: 1,
    borderColor: "#DFE3DB",
    marginBottom: 18
  },

  cardImage: {
    width: "100%",
    height: 190
  },

  cardBody: { padding: 20 },

  cardTitle: {
    color: "#244B35",
    fontSize: 21,
    fontWeight: "600",
    marginBottom: 10
  },

  formCard: {
    backgroundColor: "#FFFFFF",
    padding: 20,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: "#DFE3DB"
  },

  field: { marginBottom: 20 },

  select: {
    borderWidth: 1,
    borderColor: "#D9E1D4",
    borderRadius: 7,
    backgroundColor: "#FFFFFF",
    overflow: "hidden"
  },

  mainResult: {
    backgroundColor: "#244B35",
    borderRadius: 12,
    padding: 25,
    marginVertical: 15
  },

  mainValue: {
    color: "white",
    fontSize: 38,
    fontWeight: "700",
    marginTop: 15
  },

  resultCard: {
    padding: 22,
    backgroundColor: "white",
    borderRadius: 10,
    borderWidth: 1,
    borderColor: "#DFE3DB",
    marginBottom: 15
  },

  resultValue: {
    color: "#244B35",
    fontSize: 28,
    fontWeight: "700"
  },

  notice: {
    color: "#75643D",
    backgroundColor: "#F3EDD7",
    padding: 15,
    lineHeight: 21,
    fontSize: 12,
    borderRadius: 6,
    marginVertical: 15
  },

  error: {
    backgroundColor: "#FCECEA",
    color: "#A13737",
    padding: 12,
    borderRadius: 6,
    marginVertical: 10
  },

  navigation: {
    backgroundColor: "white",
    flexDirection: "row",
    borderTopWidth: 1,
    borderTopColor: "#DFE3DB",
    paddingVertical: 12
  },

  navItem: {
    flex: 1,
    alignItems: "center"
  },

  navIndicator: {
    width: 24,
    height: 4,
    borderRadius: 3,
    backgroundColor: "transparent",
    marginBottom: 8
  },

  navText: {
    fontSize: 12,
    color: "#68756B"
  }

});
