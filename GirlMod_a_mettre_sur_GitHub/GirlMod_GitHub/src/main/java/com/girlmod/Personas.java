package com.girlmod;

import net.minecraft.item.Item;
import net.minecraft.item.Items;

import java.util.Random;

/** Prénoms, personnalités et répliques des prétendants (en français). */
public final class Personas {
    private Personas() {}

    public static final String[] NAMES = {"Lucas", "Hugo", "Léo", "Gabriel", "Louis", "Raphaël", "Arthur", "Jules", "Adam", "Ethan", "Nathan", "Tom",
            "Théo", "Noah", "Mathis", "Enzo", "Maxime", "Antoine", "Victor", "Paul", "Axel", "Samuel", "Baptiste", "Clément", "Romain", "Alexandre",
            "Quentin", "Nicolas", "Julien", "Mathieu", "Thomas", "Simon", "Elias", "Malo", "Timéo", "Rayan", "Liam", "Oscar", "Félix", "Adrien"};
    public static final String[] BOY_KIDS = {"Léon", "Gaspard", "Ulysse", "Marius", "Nino", "Basile"};
    public static final String[] GIRL_KIDS = {"Léa", "Jade", "Louise", "Alice", "Mia", "Rose", "Lina", "Zoé"};

    public static final String[] LABELS = {"Timide", "Sportif", "Poète", "Taquin", "Protecteur", "Intello", "Aventurier", "Cuisinier"};
    public static final int COUNT = LABELS.length;

    public static final String[][] TALK = {
        {"Euh... salut. Il fait beau, non ?", "J'ai vu un joli papillon ce matin... enfin, je crois.", "Je ne suis pas doué pour parler, mais avec toi c'est facile.", "Tu veux voir ma collection de cailloux ? Non ? Pardon."},
        {"Salut ! Je cours tous les matins, tu devrais venir !", "Hier j'ai porté trois blocs de pierre d'un coup !", "Rien de tel qu'un bon entraînement. Un défi de vitesse ?", "Je voulais te montrer mes muscles... euh, mon potager."},
        {"Le vent murmurait ton nom ce matin. Enfin... peut-être.", "J'ai écrit un vers pour toi. Il rime avec « sourire ».", "Les étoiles sont jolies, mais je regarde ailleurs.", "Certains mots n'existent qu'en ta présence."},
        {"Oh, voilà la star du village !", "Tu as de la farine sur le nez. Non, je plaisante ! ...ou pas.", "Je parie que je te fais rire avant ce soir.", "On m'a dit que j'étais insupportable. Tu es d'accord ?"},
        {"Tu es en sécurité ici, je veille.", "Si quelqu'un t'embête, dis-le-moi.", "J'ai renforcé la palissade. Pour le village, bien sûr... et pour toi.", "Fais attention la nuit, les monstres rôdent."},
        {"Savais-tu que les villageois ont plusieurs métiers possibles ?", "J'ai calculé qu'on se croise bien plus souvent que la moyenne.", "Je lis un traité sur les cultures. Passionnant, vraiment.", "Ton avis m'intéresse beaucoup. Sur tout."},
        {"Demain je pars explorer une grotte ! Tu viendrais ?", "J'ai trouvé une carte au trésor. Elle est un peu mouillée.", "Le plus beau paysage que j'aie vu, c'est ici, à vrai dire.", "J'ai vaincu un creeper à mains nues. Presque."},
        {"J'ai fait mijoter un ragoût, tu en veux ?", "Rien ne vaut un pain tout chaud. Sauf ton sourire.", "Je teste une recette rien que pour toi.", "La cuisine, c'est de l'amour en assiette."}
    };
    public static final String[] CONFESS = {
        "Je... je n'arrive plus à penser à autre chose que toi. Voudrais-tu sortir avec moi ?",
        "J'ai couru trois fois autour du village pour trouver mon courage : tu veux être ma copine ?",
        "J'ai cherché mille mots, il n'en reste qu'un : reste avec moi ?",
        "Bon, j'arrête de plaisanter : tu me plais vraiment. On sort ensemble ?",
        "Je veux prendre soin de toi, tous les jours. Acceptes-tu d'être avec moi ?",
        "Après analyse, la conclusion est évidente : je t'aime. Acceptes-tu ?",
        "Je veux explorer le monde avec toi à mes côtés. Tu veux bien ?",
        "Je cuisinerai pour toi tous les jours si tu dis oui. On sort ensemble ?"};
    public static final String[] COMPLIMENTS = {"Tu rayonnes aujourd'hui.", "Ton sourire éclaire tout le village.", "Je ne me lasse pas de te voir.",
        "Tu as quelque chose de spécial.", "Personne ne ressemble à toi.", "Le village est plus beau depuis que tu es là."};
    public static final String[] FLIRT_OK = {"*rougit* Oh... tu es directe.", "Mon cœur fait un bond !", "Je... euh... merci ! Moi aussi !", "Tu me fais perdre mes mots.", "Je crois que je rougis, là."};
    public static final String[] FLIRT_FAIL = {"Euh... je ne sais pas quoi répondre.", "*détourne le regard, gêné*", "Haha... on parle d'autre chose ?"};
    public static final String[] DATE = {"Une promenade au coucher du soleil, rien que nous deux.", "On s'assoit sous un arbre et on regarde les nuages ?", "Pique-nique près de la rivière ? J'ai tout prévu !"};
    public static final String[] HUG = {"*te serre dans ses bras*", "*te prend la main et sourit*", "*pose sa tête sur ton épaule*"};
    public static final String[] GIFTS_DAILY = {"Une fleur que j'ai cueillie pour toi.", "J'ai pensé à toi en voyant ça.", "Un petit quelque chose pour ta journée."};

    public static final String[] CHEEK = {"*rougit* Oh... un bisou sur la joue ? Merci.", "*sourit timidement* Ça me fait chaud au cœur.", "*porte la main à sa joue, tout rouge*"};
    public static final String[] KISS = {"*t'embrasse tendrement*", "Un baiser, rien que pour toi.", "*te serre contre lui et t'embrasse doucement*"};
    public static final String[] DANCE = {"Rien que nous deux, et la musique du vent.", "Tu danses merveilleusement bien.", "*te fait tourner doucement*"};
    public static final String[] STARS = {"Regarde, une étoile filante ! Fais un vœu.", "Le ciel est magnifique, mais tu l'es plus encore.", "*s'allonge près de toi pour compter les étoiles*"};
    public static final String[] PICNIC = {"Un pique-nique, c'est tellement mieux à deux !", "Je ne savais pas qu'un repas pouvait être aussi bon.", "*te tend un morceau avec un grand sourire*"};
    public static final String[] SERENADE = {"*chante doucement pour toi*", "J'ai composé une chanson... elle parle de toi.", "*gratte une mélodie imaginaire en te regardant*"};
    public static final Item[][] LOVES = {
        {Items.POPPY, Items.DANDELION, Items.SWEET_BERRIES, Items.BOOK},
        {Items.APPLE, Items.COOKED_BEEF, Items.GOLDEN_CARROT, Items.COOKED_CHICKEN},
        {Items.PAPER, Items.WRITABLE_BOOK, Items.AZURE_BLUET, Items.FEATHER},
        {Items.COOKIE, Items.PUMPKIN_PIE, Items.SWEET_BERRIES, Items.HONEY_BOTTLE},
        {Items.IRON_INGOT, Items.SHIELD, Items.BREAD, Items.COOKED_PORKCHOP},
        {Items.BOOK, Items.ENCHANTED_BOOK, Items.CLOCK, Items.COMPASS},
        {Items.COMPASS, Items.MAP, Items.SPYGLASS, Items.ENDER_PEARL},
        {Items.BREAD, Items.COOKED_SALMON, Items.MUSHROOM_STEW, Items.PUMPKIN_PIE}};
    public static final Item[] UNIVERSAL = {Items.ROSE_BUSH, Items.CAKE, Items.GOLDEN_APPLE, Items.DIAMOND, Items.EMERALD, Items.PINK_PETALS};
    public static final Item[] DAILY_GIFT_ITEMS = {Items.POPPY, Items.DANDELION, Items.PINK_PETALS, Items.COOKIE, Items.APPLE, Items.SWEET_BERRIES, Items.AZURE_BLUET};

    public static String pick(String[] a, Random r) { return a[r.nextInt(a.length)]; }
}
