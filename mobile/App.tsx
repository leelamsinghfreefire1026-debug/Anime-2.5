import React, { useState } from "react";
import * as DocumentPicker from "expo-document-picker";
import {
  ActivityIndicator,
  Linking,
  Image,
  SafeAreaView,
  ScrollView,
  StatusBar,
  StyleSheet,
  Text,
  TextInput,
  Pressable,
  View,
} from "react-native";
import { generateCharacterReference, generateStory, generateStoryboard, saveProject, CharacterVisualAsset, Story, Storyboard, RenderJob, startRender, getRenderJob, getRenderVideoUrl, uploadCharacterModel } from "./src/api";

const features = [
  { number: "01", title: "Create a story", detail: "Turn an idea into scenes and dialogue." },
  { number: "02", title: "Build characters", detail: "Keep character designs consistent across scenes." },
  { number: "03", title: "Animate in 2D or 3D", detail: "Choose an animation style for your project." },
  { number: "04", title: "Export animation", detail: "Create a silent animation video, then add voice and music in CapCut." },
];

export default function App() {
  const [idea, setIdea] = useState("");
  const [style, setStyle] = useState<"2D" | "3D">("3D");
  const [tone, setTone] = useState("adventure");
  const [durationSeconds, setDurationSeconds] = useState(60);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [story, setStory] = useState<Story | null>(null);
  const [projectId, setProjectId] = useState("");
  const [saving, setSaving] = useState(false);
  const [buildingBoard, setBuildingBoard] = useState(false);
  const [storyboard, setStoryboard] = useState<Storyboard | null>(null);
  const [characterIds, setCharacterIds] = useState<string[]>([]);
  const [visualAssets, setVisualAssets] = useState<CharacterVisualAsset[]>([]);
  const [generatingVisuals, setGeneratingVisuals] = useState(false);
  const [renderJob, setRenderJob] = useState<RenderJob | null>(null);
  const [rendering, setRendering] = useState(false);
  const [checkingRender, setCheckingRender] = useState(false);
  const [uploadingCharacterId, setUploadingCharacterId] = useState("");
  const [uploadedModels, setUploadedModels] = useState<Record<string, string>>({});

  async function createStory() {
    if (idea.trim().length < 10 || loading) return;
    setLoading(true);
    setError("");
    setStory(null);
    setProjectId("");
    setCharacterIds([]);
    setVisualAssets([]);
    setStoryboard(null);
    setRenderJob(null);
    try {
      const result = await generateStory({
        idea: idea.trim(),
        animation_style: style,
        tone,
        duration_seconds: durationSeconds,
      });
      setStory(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create the story. Check your connection and try again.");
    } finally {
      setLoading(false);
    }
  }


  async function saveCurrentProject() {
    if (!story || saving) return;
    setSaving(true);
    setError("");
    try {
      const saved = await saveProject(story);
      setProjectId(saved.project_id);
      setCharacterIds(saved.character_ids);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save this project.");
    } finally {
      setSaving(false);
    }
  }

  async function buildStoryboard() {
    if (!projectId || buildingBoard) return;
    setBuildingBoard(true);
    setError("");
    try {
      setStoryboard(await generateStoryboard(projectId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not build the storyboard.");
    } finally {
      setBuildingBoard(false);
    }
  }

  async function createCharacterVisuals() {
    if (characterIds.length === 0 || generatingVisuals) return;
    setGeneratingVisuals(true);
    setError("");
    try {
      const generated: CharacterVisualAsset[] = [];
      for (const characterId of characterIds) {
        generated.push(await generateCharacterReference(characterId));
      }
      setVisualAssets(generated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not generate character reference images.");
    } finally {
      setGeneratingVisuals(false);
    }
  }

  async function chooseAndUploadModel(characterId: string) {
    if (uploadingCharacterId) return;
    setError("");
    try {
      const selection = await DocumentPicker.getDocumentAsync({
        type: "*/*",
        copyToCacheDirectory: true,
        multiple: false,
      });
      if (selection.canceled || !selection.assets?.[0]) return;
      const file = selection.assets[0];
      setUploadingCharacterId(characterId);
      const uploaded = await uploadCharacterModel(characterId, file.uri, file.name);
      setUploadedModels((current) => ({ ...current, [characterId]: uploaded.format.toUpperCase() }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not upload this character model.");
    } finally {
      setUploadingCharacterId("");
    }
  }

  async function createVideoPreview() {
    if (!projectId || rendering) return;
    setRendering(true);
    setError("");
    try {
      const job = await startRender(projectId);
      setRenderJob(job);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start the 3D preview render.");
    } finally {
      setRendering(false);
    }
  }

  async function refreshRenderStatus() {
    if (!renderJob || checkingRender) return;
    setCheckingRender(true);
    setError("");
    try {
      setRenderJob(await getRenderJob(renderJob.job_id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not refresh render status.");
    } finally {
      setCheckingRender(false);
    }
  }

  async function openRenderedVideo() {
    if (!renderJob) return;
    const url = getRenderVideoUrl(renderJob);
    if (!url) return;
    try {
      await Linking.openURL(url);
    } catch {
      setError("Could not open the rendered MP4 link on this device.");
    }
  }

  return (
    <SafeAreaView style={styles.safe}>
      <StatusBar barStyle="light-content" />
      <ScrollView contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
        <View style={styles.topLine}>
          <Text style={styles.logo}>ANIME AI</Text>
          <Text style={styles.version}>EARLY BUILD · 0.4.0</Text>
        </View>

        <View style={styles.hero}>
          <Text style={styles.eyebrow}>YOUR STORY. YOUR ANIME.</Text>
          <Text style={styles.heading}>Bring your{"\n"}imagination to life.</Text>
          <Text style={styles.subtitle}>
            Start with an idea. Build characters and scenes for your next animated story.
          </Text>
          <View style={styles.statusPill}>
            <View style={styles.statusDot} />
            <Text style={styles.statusText}>AI story API connected in code</Text>
          </View>
        </View>

        <View style={styles.creator}>
          <Text style={styles.sectionTitle}>CREATE YOUR STORY</Text>
          <Text style={styles.fieldLabel}>What is your anime about?</Text>
          <TextInput
            value={idea}
            onChangeText={setIdea}
            placeholder="A young inventor discovers a hidden city above the clouds..."
            placeholderTextColor="#687187"
            multiline
            textAlignVertical="top"
            style={styles.input}
          />
          <Text style={styles.fieldLabel}>Animation style</Text>
          <View style={styles.modeRow}>
            {(["2D", "3D"] as const).map((item) => (
              <Pressable key={item} onPress={() => setStyle(item)} style={[styles.modeButton, style === item && styles.modeButtonActive]}>
                <Text style={[styles.modeText, style === item && styles.modeTextActive]}>{item}</Text>
              </Pressable>
            ))}
          </View>
          <Text style={styles.fieldLabel}>Video length · maximum 60 seconds</Text>
          <View style={styles.modeRow}>
            {[15, 30, 45, 60].map((seconds) => (
              <Pressable key={seconds} onPress={() => setDurationSeconds(seconds)} style={[styles.modeButton, durationSeconds === seconds && styles.modeButtonActive]}>
                <Text style={[styles.modeText, durationSeconds === seconds && styles.modeTextActive]}>{seconds}s</Text>
              </Pressable>
            ))}
          </View>
          <Text style={styles.fieldLabel}>Story mood</Text>
          <View style={styles.modeRow}>
            {(["adventure", "comedy", "mystery"] as const).map((item) => (
              <Pressable key={item} onPress={() => setTone(item)} style={[styles.modeButton, tone === item && styles.modeButtonActive]}>
                <Text style={[styles.modeText, tone === item && styles.modeTextActive]}>{item.toUpperCase()}</Text>
              </Pressable>
            ))}
          </View>
          <Pressable onPress={createStory} disabled={idea.trim().length < 10 || loading} style={[styles.createButton, (idea.trim().length < 10 || loading) && styles.createButtonDisabled]}>
            {loading ? <ActivityIndicator color="#FFFFFF" /> : <Text style={styles.createButtonText}>Generate story with AI</Text>}
          </Pressable>
          {error ? <Text style={styles.error}>{error}</Text> : null}
          <Text style={styles.helper}>Requires the backend to be running and an AI provider key configured on the server.</Text>
        </View>

        {storyboard && (
          <View style={styles.result}>
            <Text style={styles.resultEyebrow}>STORYBOARD · {storyboard.shots.length} SHOTS</Text>
            {storyboard.shots.map((shot) => (
              <View key={shot.shot_number} style={styles.resultCard}>
                <Text style={styles.sceneNumber}>SHOT {shot.shot_number} · SCENE {shot.scene_number} · {shot.shot_type.toUpperCase()}</Text>
                <Text style={styles.cardTitle}>{shot.camera_direction}</Text>
                <Text style={styles.sceneNumber}>MOTION · {shot.animation_action.toUpperCase()} · {shot.motion_intensity.toUpperCase()}</Text>
                <Text style={styles.cardText}>{shot.visual_prompt}</Text>
                {shot.dialogue ? <Text style={styles.cardMuted}>Dialogue: {shot.dialogue}</Text> : null}
              </View>
            ))}
          </View>
        )}

        {projectId ? (
          <View style={styles.result}>
            <Text style={styles.resultEyebrow}>{story?.animation_style === "2D" ? "2D ANIMATION PREVIEW" : "3D VIDEO PREVIEW"}</Text>
            <Text style={styles.cardText}>{story?.animation_style === "2D" ? "Create an experimental procedural 2D cutout animation and export a silent MP4. FFmpeg is required on the backend worker." : "Create a low-detail cinematic 3D proxy preview from the saved storyboard. A Blender-enabled backend worker is required."}</Text>
            {!renderJob ? (
              <Pressable onPress={createVideoPreview} disabled={rendering} style={styles.secondaryButton}>
                {rendering ? <ActivityIndicator color="#FFFFFF" /> : <Text style={styles.createButtonText}>Render {story?.animation_style ?? "animation"} preview · {story?.duration_seconds ?? durationSeconds}s</Text>}
              </Pressable>
            ) : (
              <>
                <Text style={styles.savedLabel}>RENDER STATUS · {renderJob.status.toUpperCase()}</Text>
                {renderJob.error ? <Text style={styles.error}>{renderJob.error}</Text> : null}
                {renderJob.status !== "completed" && renderJob.status !== "failed" ? (
                  <Pressable onPress={refreshRenderStatus} disabled={checkingRender} style={styles.secondaryButton}>
                    {checkingRender ? <ActivityIndicator color="#FFFFFF" /> : <Text style={styles.createButtonText}>Refresh render status</Text>}
                  </Pressable>
                ) : null}
                {renderJob.status === "completed" && renderJob.video_url ? (
                  <Pressable onPress={openRenderedVideo} style={styles.secondaryButton}>
                    <Text style={styles.createButtonText}>Open rendered MP4</Text>
                  </Pressable>
                ) : null}
              </>
            )}
          </View>
        ) : null}

        {story && (
          <View style={styles.result}>
            <Text style={styles.resultEyebrow}>YOUR STORY · {story.animation_style}</Text>
            <Text style={styles.storyTitle}>{story.title}</Text>
            <Text style={styles.logline}>{story.logline}</Text>
            <Text style={styles.savedLabel}>VIDEO LENGTH · {story.duration_seconds}s / 60s MAX</Text>
            <View style={styles.workflowActions}>
              {!projectId ? (
                <Pressable onPress={saveCurrentProject} disabled={saving} style={styles.secondaryButton}>
                  {saving ? <ActivityIndicator color="#FFFFFF" /> : <Text style={styles.createButtonText}>Save project + characters</Text>}
                </Pressable>
              ) : (
                <>
                  <Text style={styles.savedLabel}>PROJECT SAVED · {projectId.slice(0, 8)}</Text>
                  <Pressable onPress={createCharacterVisuals} disabled={generatingVisuals} style={styles.secondaryButton}>
                    {generatingVisuals ? <ActivityIndicator color="#FFFFFF" /> : <Text style={styles.createButtonText}>Generate character reference sheets</Text>}
                  </Pressable>
                  <Pressable onPress={buildStoryboard} disabled={buildingBoard} style={styles.secondaryButton}>
                    {buildingBoard ? <ActivityIndicator color="#FFFFFF" /> : <Text style={styles.createButtonText}>Build storyboard</Text>}
                  </Pressable>
                </>
              )}
            </View>
            <Text style={styles.sectionTitle}>CHARACTERS</Text>
            {visualAssets.map((asset) => {
              const character = story.characters[characterIds.indexOf(asset.character_id)];
              return (
                <View key={asset.asset_id} style={styles.resultCard}>
                  <Text style={styles.cardTitle}>{character?.name ?? "Character"} · Reference sheet</Text>
                  <Image source={{ uri: asset.image_url }} style={styles.referenceImage} resizeMode="contain" />
                </View>
              );
            })}
            {story.characters.map((character, index) => {
              const characterId = characterIds[index];
              const isUploading = uploadingCharacterId === characterId;
              return (
                <View key={character.name + index} style={styles.resultCard}>
                  <Text style={styles.cardTitle}>{character.name} · {character.role}</Text>
                  <Text style={styles.cardText}>{character.appearance}</Text>
                  <Text style={styles.cardMuted}>Personality: {character.personality}</Text>
                  {characterId ? (
                    <>
                      <Pressable
                        onPress={() => chooseAndUploadModel(characterId)}
                        disabled={Boolean(uploadingCharacterId)}
                        style={[styles.secondaryButton, { marginTop: 12 }]}
                      >
                        {isUploading ? <ActivityIndicator color="#FFFFFF" /> : (
                          <Text style={styles.createButtonText}>
                            {uploadedModels[characterId] ? "Replace 3D model" : "Upload 3D model"}
                          </Text>
                        )}
                      </Pressable>
                      {uploadedModels[characterId] ? (
                        <Text style={styles.savedLabel}>MODEL UPLOADED · {uploadedModels[characterId]}</Text>
                      ) : (
                        <Text style={styles.helper}>Choose an original .GLB, .GLTF or .FBX model (max 100 MB).</Text>
                      )}
                    </>
                  ) : null}
                </View>
              );
            })}
            <Text style={styles.sectionTitle}>SCENES</Text>
            {story.scenes.map((scene) => (
              <View key={scene.number} style={styles.resultCard}>
                <Text style={styles.sceneNumber}>SCENE {scene.number}</Text>
                <Text style={styles.cardTitle}>{scene.title}</Text>
                <Text style={styles.cardMuted}>Location: {scene.location}</Text>
                <Text style={styles.cardText}>{scene.action}</Text>
                <Text style={styles.cardMuted}>Dialogue: {scene.dialogue}</Text>
                <Text style={styles.promptText}>Visual direction: {scene.visual_prompt}</Text>
              </View>
            ))}
          </View>
        )}

        <Text style={styles.sectionTitle}>THE FULL CREATION WORKFLOW</Text>
        {features.map((feature) => (
          <View key={feature.number} style={styles.feature}>
            <Text style={styles.featureNumber}>{feature.number}</Text>
            <View style={styles.featureCopy}>
              <Text style={styles.featureTitle}>{feature.title}</Text>
              <Text style={styles.featureDetail}>{feature.detail}</Text>
            </View>
            <Text style={styles.arrow}>›</Text>
          </View>
        ))}
        <Text style={styles.footer}>Story planning, character memory, reference sheets and render-job controls are integrated. A Blender-enabled backend worker is required for the current proxy MP4; final-quality 2D/3D animation is in development. Anime 2.5 exports silent animation video only. Create voice and music separately, then combine them with the video in CapCut.</Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: "#090B12" },
  container: { padding: 22, paddingTop: 18, paddingBottom: 40 },
  topLine: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  logo: { color: "#FFFFFF", fontSize: 16, fontWeight: "900", letterSpacing: 2 },
  version: { color: "#7F879A", fontSize: 10, letterSpacing: 1 },
  hero: { paddingTop: 44, paddingBottom: 30 },
  eyebrow: { color: "#A78BFA", fontSize: 11, fontWeight: "800", letterSpacing: 2 },
  heading: { color: "#FFFFFF", fontSize: 43, lineHeight: 49, fontWeight: "900", marginTop: 14 },
  subtitle: { color: "#A7AEC0", fontSize: 15, lineHeight: 23, marginTop: 16, maxWidth: 310 },
  statusPill: { flexDirection: "row", alignItems: "center", alignSelf: "flex-start", backgroundColor: "#171D2A", paddingHorizontal: 12, paddingVertical: 9, borderRadius: 20, marginTop: 20 },
  statusDot: { width: 7, height: 7, borderRadius: 4, backgroundColor: "#55D6A5", marginRight: 8 },
  statusText: { color: "#D8DEEA", fontSize: 11, fontWeight: "600" },
  sectionTitle: { color: "#A0A9BC", fontSize: 10, fontWeight: "900", letterSpacing: 2, marginBottom: 14, marginTop: 10 },
  creator: { backgroundColor: "#121622", borderWidth: 1, borderColor: "#222A3B", borderRadius: 18, padding: 16, marginBottom: 28 },
  fieldLabel: { color: "#E6E9F1", fontSize: 13, fontWeight: "700", marginBottom: 9, marginTop: 8 },
  input: { minHeight: 100, borderWidth: 1, borderColor: "#30394D", borderRadius: 12, padding: 13, color: "#FFFFFF", fontSize: 14, lineHeight: 21, backgroundColor: "#0C101A" },
  modeRow: { flexDirection: "row", gap: 8, marginBottom: 12 },
  modeButton: { flex: 1, paddingVertical: 11, borderWidth: 1, borderColor: "#30394D", borderRadius: 10, alignItems: "center" },
  modeButtonActive: { borderColor: "#A78BFA", backgroundColor: "#28213F" },
  modeText: { color: "#9BA4B8", fontSize: 11, fontWeight: "800" },
  modeTextActive: { color: "#D8C8FF" },
  createButton: { backgroundColor: "#8B5CF6", paddingVertical: 15, borderRadius: 11, alignItems: "center", minHeight: 48, justifyContent: "center" },
  createButtonDisabled: { opacity: 0.4 },
  createButtonText: { color: "#FFFFFF", fontSize: 14, fontWeight: "800" },
  error: { color: "#FF9B9B", fontSize: 12, lineHeight: 18, marginTop: 12 },
  helper: { color: "#778197", fontSize: 10, lineHeight: 15, marginTop: 10 },
  workflowActions: { gap: 10, marginBottom: 18 },
  referenceImage: { width: "100%", height: 280, backgroundColor: "#FFFFFF", borderRadius: 8 },
  secondaryButton: { backgroundColor: "#514078", paddingVertical: 13, borderRadius: 11, alignItems: "center", minHeight: 46, justifyContent: "center" },
  savedLabel: { color: "#8FE0BE", fontSize: 10, fontWeight: "800", letterSpacing: 1 },
  result: { backgroundColor: "#101522", borderWidth: 1, borderColor: "#34304B", borderRadius: 18, padding: 16, marginBottom: 28 },
  resultEyebrow: { color: "#C4A9FF", fontSize: 9, fontWeight: "900", letterSpacing: 1.5 },
  storyTitle: { color: "#FFFFFF", fontSize: 25, lineHeight: 31, fontWeight: "900", marginTop: 10 },
  logline: { color: "#B3BBD0", fontSize: 13, lineHeight: 20, marginTop: 8, marginBottom: 18 },
  resultCard: { backgroundColor: "#171D2A", borderRadius: 12, padding: 13, marginBottom: 9 },
  cardTitle: { color: "#FFFFFF", fontSize: 14, fontWeight: "800", marginBottom: 6 },
  cardText: { color: "#C1C8D7", fontSize: 12, lineHeight: 18 },
  cardMuted: { color: "#929DB2", fontSize: 11, lineHeight: 17, marginTop: 6 },
  sceneNumber: { color: "#B99BFF", fontSize: 9, fontWeight: "900", letterSpacing: 1, marginBottom: 6 },
  promptText: { color: "#AFA0D8", fontSize: 11, lineHeight: 17, marginTop: 8 },
  feature: { flexDirection: "row", alignItems: "center", backgroundColor: "#121622", borderWidth: 1, borderColor: "#222A3B", borderRadius: 15, padding: 16, marginBottom: 10 },
  featureNumber: { color: "#A78BFA", fontSize: 12, fontWeight: "800", width: 34 },
  featureCopy: { flex: 1 },
  featureTitle: { color: "#F5F6FA", fontSize: 15, fontWeight: "700" },
  featureDetail: { color: "#929BAF", fontSize: 12, lineHeight: 18, marginTop: 4 },
  arrow: { color: "#707A91", fontSize: 25, marginLeft: 8 },
  footer: { color: "#667087", fontSize: 11, lineHeight: 17, textAlign: "center", marginTop: 22 },
});
