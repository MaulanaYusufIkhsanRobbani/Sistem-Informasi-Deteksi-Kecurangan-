import { useCallback, useState } from "react";
import { useInlineNotification } from "../components/Inline";
import { SymptomDefinition } from "../components/symptomDefinitions";

interface UseSymptomDefinitionPopupOptions {
  fetchExplainer: (identifier: string) => Promise<any>;
  definitionsMap: Map<string, SymptomDefinition>;
}

export const useSymptomDefinitionPopup = ({
  fetchExplainer,
  definitionsMap,
}: UseSymptomDefinitionPopupOptions) => {
  const [symptomPopupOpen, setSymptomPopupOpen] = useState(false);
  const [selectedSymptomDef, setSelectedSymptomDef] = useState<any>(null);
  const [explainerData, setExplainerData] = useState<any>(null);
  const [isLoadingExplainer, setIsLoadingExplainer] = useState(false);
  const { showNotification } = useInlineNotification();

  const loadExplainer = useCallback(
    async (identifier: string) => {
      setIsLoadingExplainer(true);
      setExplainerData(null);
      try {
        const data = await fetchExplainer(identifier);
        setExplainerData(data);
      } catch {
        showNotification("Gagal memuat data ML Explainer", "error");
        setExplainerData(null);
      } finally {
        setIsLoadingExplainer(false);
      }
    },
    [fetchExplainer, showNotification],
  );

  const openSymptomPopup = useCallback(
    async (symptomId: string, identifier?: string) => {
      const isMlSymptom = symptomId.trim().includes("Machine Learning");
      if (isMlSymptom && identifier) {
        setSelectedSymptomDef({ name: symptomId, definition: "" });
        setSymptomPopupOpen(true);
        await loadExplainer(identifier);
        return;
      }

      const def = definitionsMap.get(symptomId);
      setExplainerData(null);
      setSelectedSymptomDef(
        def || {
          name: symptomId,
          definition: "Definisi symptom tidak tersedia.",
        },
      );
      setSymptomPopupOpen(true);
    },
    [definitionsMap, loadExplainer],
  );

  const closeSymptomPopup = useCallback(() => {
    setSymptomPopupOpen(false);
    setSelectedSymptomDef(null);
    setExplainerData(null);
    setIsLoadingExplainer(false);
  }, []);

  return {
    symptomPopupOpen,
    selectedSymptomDef,
    explainerData,
    isLoadingExplainer,
    openSymptomPopup,
    closeSymptomPopup,
  };
};
