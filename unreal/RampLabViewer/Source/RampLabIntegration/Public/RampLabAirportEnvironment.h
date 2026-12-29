#pragma once

#include "CoreMinimal.h"
#include "CesiumIonRasterOverlay.h"
#include "GameFramework/Actor.h"
#include "RampLabAirportEnvironment.generated.h"

class ACesium3DTileset;
class ACesiumGeoreference;
class UCesiumIonServer;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UPrimitiveComponent;
class USceneComponent;
class UStaticMesh;
class UInstancedStaticMeshComponent;
class UTexture2D;
class UStaticMeshComponent;
class UTextRenderComponent;

struct FAirportBoxInstanceBatch
{
    UMaterialInterface* Material{nullptr};
    UInstancedStaticMeshComponent* Component{nullptr};
    bool bCastShadow{false};
};

UCLASS()
class RAMPLABINTEGRATION_API URampLabIonRasterOverlay final : public UCesiumIonRasterOverlay
{
    GENERATED_BODY()

public:
    void EnableOnScreenCredits() { ShowCreditsOnScreen = true; }
};

UCLASS()
class RAMPLABINTEGRATION_API ARampLabAirportEnvironment final : public AActor
{
    GENERATED_BODY()

public:
    ARampLabAirportEnvironment();
    virtual void BeginPlay() override;

    [[nodiscard]] bool IsCesiumConnected() const noexcept { return bCesiumConnected; }
    [[nodiscard]] FString GetCesiumStatus() const { return CesiumStatus; }

private:
    UFUNCTION()
    void HandleTerrainLoaded();
    void BuildGeographicContext();
    void BuildOperationalContext();
    void AddBox(const FString& Name, FVector LocationCm, FVector SizeMeters, float YawDegrees,
        UMaterialInstanceDynamic* Material, bool bCastShadow = true);
    void AddRotatedBox(const FString& Name, FVector LocationCm, FVector SizeMeters, FRotator Rotation,
        UMaterialInstanceDynamic* Material, bool bCastShadow = true);
    void AddStaticAsset(const FString& Name, UStaticMesh* Mesh, FVector LocationCm,
        FVector Scale, float YawDegrees = 0.0f, float RollDegrees = 0.0f, float PitchDegrees = 0.0f);
    UMaterialInstanceDynamic* CreateMaterial(FLinearColor Color);

    UPROPERTY() TObjectPtr<USceneComponent> SceneRoot;
    UPROPERTY() TObjectPtr<UStaticMesh> CubeMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> CylinderMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> ConeMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> SphereMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> BroadleafTreeMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> NearFieldBroadleafTreeMesh;
    UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> BroadleafTreeMaterials;
    UPROPERTY() TObjectPtr<UStaticMesh> DemoAirportTerrainMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> MroHangarMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> OriginalMaintenanceHangarMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> OriginalAirsideOpsAnnexMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> OriginalCargoHangarMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> StaticDisplayTurbopropMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> StaticDisplayRegionalJetMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> StaticDisplayBusinessJetMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> GseDepotCanopyMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> OriginalFboTerminalMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> TerminalConcourseMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> RegionalConcourseMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> CivicTerminalMesh;
    UPROPERTY() TArray<TObjectPtr<UStaticMesh>> TerminalParkedCarMeshes;
    UPROPERTY() TObjectPtr<UStaticMesh> Cc0AircraftHangarMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> Cc0AirportTerminalMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> Cc0AirportTerminalNoBridgesMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> Cc0FenceBayMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> Cc0PolyHavenFencePanelMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> Cc0GroundPowerUnitMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> ControlTowerMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> ApronLightMastMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> CcByWindsockMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> Cc0BaggageTugMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> Cc0BaggageCartMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> Gpl2GoldhofertPushbackMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> Gpl2CateringTruckMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> Gpl2BaggageCartTrainMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> RampLabBaggageTractorMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> TevyStaticBaggageTrainMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> RampLabBaggageTractorVariant1Mesh;
    UPROPERTY() TObjectPtr<UStaticMesh> RampLabBaggageTractorVariant2Mesh;
    UPROPERTY() TObjectPtr<UStaticMesh> RampLabBaggageTractorVariant3Mesh;
    UPROPERTY() TObjectPtr<UStaticMesh> RampLabBaggageTrailerMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> RampLabBaggageTrailerVariant1Mesh;
    UPROPERTY() TObjectPtr<UStaticMesh> RampLabBaggageTrailerVariant2Mesh;
    UPROPERTY() TObjectPtr<UStaticMesh> RampLabBaggageTrailerVariant3Mesh;
    UPROPERTY() TObjectPtr<UStaticMesh> RampLabBeltLoaderMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> RampLabPushbackTractorMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> RampLabFuelServiceTruckMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> Cc0BulkFuelStoreMesh;
    UPROPERTY() TObjectPtr<UMaterialInterface> BaseMaterial;
    UPROPERTY() TObjectPtr<UMaterialInterface> PavementMaterial;
    UPROPERTY() TObjectPtr<UMaterialInterface> ApronConcreteMaterial;
    UPROPERTY() TObjectPtr<UMaterialInterface> AsphaltColorMaterial;
    UPROPERTY() TObjectPtr<UMaterialInterface> DemoTerrainMaterial;
    UPROPERTY() TObjectPtr<UMaterialInterface> HangarFacadeMaterial;
    UPROPERTY() TObjectPtr<UMaterialInterface> FboFacadeConcreteMaterial;
    UPROPERTY() TObjectPtr<UTexture2D> ConcreteTexture;
    UPROPERTY() TObjectPtr<UTexture2D> ApronWearTexture;
    UPROPERTY() TObjectPtr<UMaterialInterface> ServiceWearMaterial;
    UPROPERTY() TObjectPtr<UTexture2D> AirfieldTurfTexture;
    UPROPERTY(Transient) TObjectPtr<UTexture2D> DemoFieldColor;
    UPROPERTY(Transient) TObjectPtr<UTexture2D> DemoApronMacroColor;
    UPROPERTY() TObjectPtr<UTexture2D> AsphaltTexture;
    UPROPERTY() TObjectPtr<UTexture2D> GrassTexture;
    UPROPERTY() TObjectPtr<UTexture2D> SparseGrassDiffuseTexture;
    UPROPERTY() TObjectPtr<UTexture2D> SparseGrassNormalTexture;
    UPROPERTY() TObjectPtr<UTexture2D> SparseGrassRoughnessTexture;
    UPROPERTY() TObjectPtr<ACesiumGeoreference> Georeference;
    UPROPERTY() TObjectPtr<UCesiumIonServer> IonServer;
    UPROPERTY() TObjectPtr<ACesium3DTileset> Terrain;
    UPROPERTY() TArray<TObjectPtr<UPrimitiveComponent>> StaticGeometry;
    TArray<FAirportBoxInstanceBatch> BoxInstanceBatches;
    UPROPERTY() TArray<TObjectPtr<UTextRenderComponent>> AirportMarkings;
    bool bCesiumConnected{false};
    FString CesiumStatus{TEXT("Not initialized")};
};
