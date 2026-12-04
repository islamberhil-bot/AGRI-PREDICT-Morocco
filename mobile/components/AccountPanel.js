import React, { useEffect, useState } from "react";
import {
  View, Text, TextInput, TouchableOpacity
} from "react-native";

export default function AccountPanel({
  request,
  onPasswordChanged,
  logout
}) {

  const [profile, setProfile] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const [oldPassword, setOldPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [changePassword, setChangePassword] = useState(false);

  useEffect(() => {
    request("account")
      .then(setProfile)
      .catch(e => setError(e.message));
  }, []);

  async function save() {

    setError("");
    setMessage("");
    setBusy(true);

    try {
      setProfile(await request("account", "PUT", profile));
      setMessage("Vos informations ont ete enregistrees.");
    } catch(e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function updatePassword() {

    setError("");
    setBusy(true);

    try {
      await request("password", "POST", {
        old_password: oldPassword,
        new_password1: newPassword,
        new_password2: confirmation
      });

      onPasswordChanged();

    } catch(e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  const inputStyle = {
    borderWidth: 1,
    borderColor: "#D9E1D4",
    backgroundColor: "white",
    padding: 14,
    borderRadius: 7,
    marginBottom: 18,
    marginTop: 8
  };

  function button(title, action) {
    return (
      <TouchableOpacity
        disabled={busy}
        onPress={action}
        style={{
          backgroundColor: "#244B35",
          padding: 15,
          borderRadius: 8,
          marginVertical: 8,
          opacity: busy ? 0.5 : 1
        }}>
        <Text style={{
          color: "white",
          textAlign: "center",
          fontWeight: "600"
        }}>
          {title}
        </Text>
      </TouchableOpacity>
    );
  }

  return (
    <View style={{
      backgroundColor: "white",
      padding: 20,
      borderRadius: 12
    }}>

      {!!error && <Text style={{color:"#A13737"}}>{error}</Text>}
      {!!message && <Text style={{color:"#244B35"}}>{message}</Text>}

      {profile && (
        <>
          {[
            ["first_name", "Prenom"],
            ["last_name", "Nom"],
            ["email", "Adresse email"],
            ["phone", "Telephone"]
          ].map(([key, title]) => (
            <View key={key}>
              <Text style={{color:"#52664E"}}>{title}</Text>
              <TextInput
                style={inputStyle}
                value={profile[key] || ""}
                keyboardType={
                  key === "email" ? "email-address" :
                  key === "phone" ? "phone-pad" : "default"
                }
                onChangeText={value =>
                  setProfile(p => ({...p, [key]:value}))
                }
              />
            </View>
          ))}

          {button("Enregistrer mes informations", save)}

          {button(
            "Modifier mon mot de passe",
            () => setChangePassword(!changePassword)
          )}

          {changePassword && (
            <>
              <Text>Mot de passe actuel</Text>
              <TextInput style={inputStyle}
                         secureTextEntry
                         value={oldPassword}
                         onChangeText={setOldPassword} />

              <Text>Nouveau mot de passe</Text>
              <TextInput style={inputStyle}
                         secureTextEntry
                         value={newPassword}
                         onChangeText={setNewPassword} />

              <Text>Confirmation</Text>
              <TextInput style={inputStyle}
                         secureTextEntry
                         value={confirmation}
                         onChangeText={setConfirmation} />

              {button("Confirmer le changement", updatePassword)}
            </>
          )}
        </>
      )}

      {button("Se deconnecter", logout)}

    </View>
  );
}
