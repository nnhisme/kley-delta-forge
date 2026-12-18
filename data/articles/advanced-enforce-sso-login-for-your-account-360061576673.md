# Advanced: Enforce SSO login for your account

Article URL: https://support.optisigns.com/hc/fr/articles/360061576673-Advanced-Enforce-SSO-login-for-your-account

### Dans cet article, nous allons vous expliquer comment imposer les connexions SSO pour votre compte OptiSigns.

- [Configuration de l'application SSO de base (Microsoft, Facebook, Google)](#BasicSSO)
- [Configuration de l'application SSO SAML (MS Entra ID, Okta, OneLogin, Google Workspace)](#SAML)

Par défaut, OptiSigns permet l'utilisation de comptes Google, Facebook ou Microsoft pour accéder au portail OptiSigns :

![optisigns sso options](https://support.optisigns.com/hc/article_attachments/43405565882771)

Cependant, certaines organisations ont des exigences pour imposer la connexion SSO à des fins d'authentification à deux facteurs et de protection par mot de passe. OptiSigns prend en charge cette fonctionnalité via Microsoft Entra ID et Google GSuite, ainsi que diverses options SAML nécessitant une personnalisation de marque.

---

## Configuration de l'application SSO de base

Pour configurer l'application SSO de base, accédez à la page **Préférences** dans votre portail OptiSigns :

![optisigns preferences tab](https://support.optisigns.com/hc/article_attachments/43405556634131)

Vous trouverez l'option **Imposer le SSO du compte** dans la section « Général », tout en haut de la page.

![optisigns enforce sso option](https://support.optisigns.com/hc/article_attachments/43405556634643)

En cliquant dessus, plusieurs options déroulantes s'afficheront :

![optisigns enforce sso dropdown options](https://support.optisigns.com/hc/article_attachments/43405565884691)

La sélection de l'une ou l'autre option obligera tous les utilisateurs se connectant à OptiSigns à le faire avec leur compte Google ou Microsoft. Si un utilisateur tente de se connecter d'une autre manière, il recevra cette erreur :

![optisigns failed login error example](https://support.optisigns.com/hc/article_attachments/43405565886227)

Pour plus d'informations, consultez notre guide sur la **[Gestion des utilisateurs](https://support.optisigns.com/hc/en-us/articles/360046356113-Advanced-Security-Managing-User-Roles#AddingorInviting)**.

**Remarques :** Vous devrez utiliser l'adresse officielle <https://app.optisigns.com/> pour vous connecter et imposer le SSO. Vous ne pouvez pas utiliser un domaine personnalisé avec l'option Imposer le SSO, car l'URL du domaine personnalisé ne dispose pas de connexion SSO.

---

## Configuration de l'application SSO SAML (MS Entra ID, Okta, OneLogin, Google Workspace)

|  |
| --- |
| **REMARQUE :**  Cette fonctionnalité est disponible pour les utilisateurs des forfaits **Pro Plus**, **Engage** et **Enterprise**. |

La configuration de l'application SSO SAML nécessite la configuration d'un sous-domaine, puis la configuration de vos paramètres sur le client de votre choix.

Nous avons de nombreux articles couvrant ce processus, ainsi que les meilleures pratiques générales :

- [**Stratégie d'intégration SAML et meilleures pratiques**](https://support.optisigns.com/hc/en-us/articles/4407128433299-SAML-integration-strategy-best-practice)
- [**Configuration SSO SAML 2.0 avec Microsoft Entra ID**](https://support.optisigns.com/hc/en-us/articles/4407252213395-How-to-Set-Up-SAML-2-0-with-OptiSigns-and-MS-Entra-ID-formerly-Azure-AD)
- [**Configuration SSO SAML 2.0 avec Okta**](https://support.optisigns.com/hc/en-us/articles/4404590815635-How-to-set-up-SAML-2-0-with-OptiSigns-and-Okta)
- [**Configuration SSO SAML 2.0 avec OneLogin**](https://support.optisigns.com/hc/en-us/articles/4407386819731-How-to-set-up-SAML-2-0-with-OptiSigns-and-OneLogin)
- [**Configuration SSO SAML 2.0 avec Google Workspace**](https://support.optisigns.com/hc/en-us/articles/4407493404307-How-to-set-up-SAML-2-0-with-OptiSigns-and-Google-Workspace)

Veuillez suivre l'un de ces guides pour configurer le SSO via SAML.

### **C'est tout !**

OptiSigns est le leader des [logiciels d'affichage dynamique](https://www.optisigns.com/). Si vous avez des questions supplémentaires ou des commentaires sur OptiSigns, n'hésitez pas à contacter notre équipe d'assistance à l'adresse [support@optisigns.com](mailto:support@optisigns.com).
