/* Copyright (c) 2023 Big Ladder Software LLC. All rights reserved.
 * See the LICENSE file for additional terms and conditions. */

// HPWHsim
#include "HPWH.hh"
#include "HPWHFitter.hh"
#include "unit-test.hh"

struct MeasureMetricsTest : public testing::Test
{
    HPWH::FirstHourRating firstHourRating;
    HPWH::TestSummary testSummary;
};

/*
 * AquaThermAire tests
 */
TEST_F(MeasureMetricsTest, AquaThermAire)
{
    // get preset model
    HPWH hpwh;
    const std::string modelName = "AquaThermAire";
    hpwh.initPreset(modelName);

    EXPECT_NO_THROW(firstHourRating = hpwh.findFirstHourRating())
        << "Could not complete first-hour rating test.";

    EXPECT_EQ(firstHourRating.designation, HPWH::FirstHourRating::Designation::Medium);

    EXPECT_NO_THROW(testSummary =
                        hpwh.run24hrTest(HPWH::testConfiguration_UEF, firstHourRating.designation))
        << "Could not complete 24-hr test.";

    EXPECT_TRUE(testSummary.qualifies);
    EXPECT_NEAR(firstHourRating.drawVolume_L, 272.5659, 1.e-4);

    EXPECT_NEAR(testSummary.EF, 2.6728, 1.e-4);
}

/*
 * AOSmithHPTS50 tests
 */
TEST_F(MeasureMetricsTest, AOSmithHPTS50)
{
    // get preset model
    HPWH hpwh;
    const std::string modelName = "AOSmithHPTS50";
    hpwh.initPreset(modelName);

    EXPECT_NO_THROW(firstHourRating = hpwh.findFirstHourRating())
        << "Could not complete first-hour rating test.";

    EXPECT_EQ(firstHourRating.designation, HPWH::FirstHourRating::Designation::Low);

    EXPECT_NO_THROW(testSummary =
                        hpwh.run24hrTest(HPWH::testConfiguration_UEF, firstHourRating.designation))
        << "Could not complete complete 24-hr test.";

    EXPECT_TRUE(testSummary.qualifies);
    EXPECT_NEAR(firstHourRating.drawVolume_L, 188.0302, 1.e-4);

    EXPECT_NEAR(testSummary.EF, 4.0834, 1.e-4);
}

/*
 * AOSmithHPTS80 tests
 */
TEST_F(MeasureMetricsTest, AOSmithHPTS80)
{
    // get preset model
    HPWH hpwh;
    const std::string modelName = "AOSmithHPTS80";
    hpwh.initPreset(modelName);

    EXPECT_NO_THROW(firstHourRating = hpwh.findFirstHourRating())
        << "Could not complete first-hour rating test.";

    EXPECT_EQ(firstHourRating.designation, HPWH::FirstHourRating::Designation::High);

    EXPECT_NO_THROW(testSummary =
                        hpwh.run24hrTest(HPWH::testConfiguration_UEF, firstHourRating.designation))
        << "Could not complete complete 24-hr test.";

    EXPECT_TRUE(testSummary.qualifies);
    EXPECT_NEAR(firstHourRating.drawVolume_L, 310.8838, 1.e-4);
    EXPECT_NEAR(testSummary.EF, 4.3865, 1.e-4);
}

/*
 * make Tier-4 from UEF only
 */
TEST_F(MeasureMetricsTest, MakeGenericTier4_UEF)
{
    // get preset model
    HPWH hpwh;
    const std::string modelName = "Rheem2020Prem50";
    hpwh.initPreset(modelName);
    hpwh.makeCondenserPerformance(HPWH::tier4);

    EXPECT_NO_THROW(firstHourRating = hpwh.findFirstHourRating())
        << "Could not complete first-hour rating sequence.";

    constexpr double UEF = 4.3;
    EXPECT_NO_THROW(hpwh.makeGenericUEF(UEF, firstHourRating.designation, HPWH::tier4))
        << "Could not make generic model.";

    { // verify UEF
        EXPECT_NO_THROW(testSummary = hpwh.run24hrTest(HPWH::testConfiguration_UEF,
                                                       firstHourRating.designation))
            << "Could not complete complete 24-hr test.";
        EXPECT_NEAR(testSummary.EF, UEF, 1.e-12) << "Did not measure expected UEF";
    }
}

/*
 * make Tier-4
 */
TEST_F(MeasureMetricsTest, MakeGenericTier4_E50_UEF_E95)
{
    // get preset model
    HPWH hpwh;
    const std::string modelName = "Rheem2020Prem50";
    hpwh.initPreset(modelName);
    hpwh.makeCondenserPerformance(HPWH::tier4);

    EXPECT_NO_THROW(firstHourRating = hpwh.findFirstHourRating())
        << "Could not complete first-hour rating test.";

    constexpr double E50 = 3.7;
    constexpr double UEF = 4.3;
    constexpr double E95 = 4.9;

    EXPECT_NO_THROW(
        hpwh.makeGenericE50_UEF_E95(E50, UEF, E95, firstHourRating.designation, HPWH::tier4))
        << "Could not make generic model.";

    { // verify E50
        EXPECT_NO_THROW(testSummary = hpwh.run24hrTest(HPWH::testConfiguration_E50,
                                                       firstHourRating.designation))
            << "Could not complete complete 24-hr test.";
        EXPECT_NEAR(testSummary.EF, E50, 1.e-12) << "Did not measure expected E50";
    }
    { // verify UEF
        EXPECT_NO_THROW(testSummary = hpwh.run24hrTest(HPWH::testConfiguration_UEF,
                                                       firstHourRating.designation))
            << "Could not complete complete 24-hr test.";
        EXPECT_NEAR(testSummary.EF, UEF, 1.e-12) << "Did not measure expected UEF";
    }
    { // verify E95
        EXPECT_NO_THROW(testSummary = hpwh.run24hrTest(HPWH::testConfiguration_E95,
                                                       firstHourRating.designation))
            << "Could not complete complete 24-hr test.";
        EXPECT_NEAR(testSummary.EF, E95, 1.e-12) << "Did not measure expected E95";
    }
}

/*
 * Cool Climate Efficiency calculation, NEEA AWHS v7.0 Appendix B.1.2.
 * Expected values are derived in degF from E50 = 2.0 and E67 = 3.0,
 * so the measured-efficiency line is E_j = 2 + (T_j - 50) / 17.5.
 * With UA = 0, the resistance-only efficiency E_R,j is exactly 1.
 */
TEST_F(MeasureMetricsTest, CalcCCE)
{
    constexpr double E50 = 2.0;
    constexpr double E67 = 3.0;
    const double dailyVolume_L = GAL_TO_L(38.);
    auto lineEfficiency = [](double T_F) { return 2.0 + (T_F - 50.) / 17.5; };

    { // no resistance use, cutoff below all bins: line over every bin
        auto cceSummary = HPWH::calcCCE(E50, E67, 0., F_TO_C(-20.), dailyVolume_L, false);
        ASSERT_EQ(cceSummary.binResults.size(), 10);
        for (const auto& binResult : cceSummary.binResults)
        {
            EXPECT_FALSE(binResult.isResistanceOnly);
            EXPECT_NEAR(binResult.efficiency, lineEfficiency(C_TO_F(binResult.T_C)), 1.e-9);
        }
        // sum(f_j) = 0.998, sum(f_j * (T_j - 50)) = 5.341
        // CCE = 2 * 0.998 + 5.341 / 17.5
        EXPECT_NEAR(cceSummary.CCE, 2.3012, 1.e-9);
    }

    { // no resistance at E50, cutoff 37 degF: 32 degF bin is resistance-only
        auto cceSummary = HPWH::calcCCE(E50, E67, 0., F_TO_C(37.), dailyVolume_L, false);
        EXPECT_NEAR(C_TO_F(cceSummary.compressorCutoffT_C), 37., 1.e-9);
        for (const auto& binResult : cceSummary.binResults)
        {
            double T_F = C_TO_F(binResult.T_C);
            EXPECT_EQ(binResult.isResistanceOnly, T_F < 37.);
            EXPECT_NEAR(binResult.efficiency, (T_F < 37.) ? 1. : lineEfficiency(T_F), 1.e-9);
        }
        // CCE = 2.3012 - 0.040 * (2 - 18 / 17.5) + 0.040 * 1
        EXPECT_NEAR(cceSummary.CCE, 2.3012 + 0.040 * (1. - (2. - 18. / 17.5)), 1.e-9);
    }

    { // resistance at E50, cutoff 42 degF
        auto cceSummary = HPWH::calcCCE(E50, E67, 0., F_TO_C(42.), dailyVolume_L, true);
        // m_compT50 = (2 - 1) / (50 - 42) per degF; capped at E67 above 67.5 degF
        const std::vector<std::pair<double, double>> expected = {{77., 3.0},
                                                                 {72., 3.0},
                                                                 {67., lineEfficiency(67.)},
                                                                 {62., lineEfficiency(62.)},
                                                                 {57., lineEfficiency(57.)},
                                                                 {52., lineEfficiency(52.)},
                                                                 {47., 2. - 3. / 8.},
                                                                 {42., 2. - 8. / 8.},
                                                                 {37., 1.},
                                                                 {32., 1.}};
        ASSERT_EQ(cceSummary.binResults.size(), expected.size());
        for (std::size_t i = 0; i < expected.size(); ++i)
        {
            EXPECT_NEAR(C_TO_F(cceSummary.binResults[i].T_C), expected[i].first, 1.e-9);
            EXPECT_NEAR(cceSummary.binResults[i].efficiency, expected[i].second, 1.e-9);
        }
        EXPECT_NEAR(cceSummary.CCE, 2.164825, 1.e-6);
    }

    { // self-reported cutoff rounds to the nearest bin center (Appendix B.2 examples)
        EXPECT_NEAR(
            C_TO_F(
                HPWH::calcCCE(E50, E67, 0., F_TO_C(40.), dailyVolume_L, false).compressorCutoffT_C),
            42.,
            1.e-9);
        EXPECT_NEAR(
            C_TO_F(
                HPWH::calcCCE(E50, E67, 0., F_TO_C(39.), dailyVolume_L, false).compressorCutoffT_C),
            37.,
            1.e-9);
    }

    { // resistance-only efficiency agrees with the specification's Btu-based Eqs. 8-10
        constexpr double UA_BtuperhF = 2.0;
        constexpr double kJ_per_kWh = 3600.;
        const double UA_kJperhC = UA_BtuperhF * (kJ_per_kWh / BTUperKWH) * FperC;
        auto cceSummary = HPWH::calcCCE(E50, E67, UA_kJperhC, F_TO_C(37.), dailyVolume_L, false);
        const double waterHeatingEnergy_Btu = 313.1 * 0.998 * 75. / 0.98;
        const double standbyEnergy_Btu = UA_BtuperhF * (125. - 32.) * 24.;
        EXPECT_NEAR(cceSummary.binResults.back().efficiency,
                    waterHeatingEnergy_Btu / (waterHeatingEnergy_Btu + standbyEnergy_Btu),
                    2.e-3);
    }
}

/*
 * Cool Climate Efficiency measured for preset models
 */
TEST_F(MeasureMetricsTest, MeasureCCE)
{
    { // compressor operates over all bins
        HPWH hpwh;
        hpwh.initPreset("AquaThermAire");
        HPWH::CCE_Summary cceSummary;
        EXPECT_NO_THROW(cceSummary = hpwh.measureCCE()) << "Could not measure CCE.";
        EXPECT_EQ(cceSummary.designation, HPWH::FirstHourRating::Designation::Medium);
        EXPECT_NEAR(cceSummary.dailyVolume_L, GAL_TO_L(55.), 1.e-9);
        EXPECT_NEAR(cceSummary.E67, 2.6728, 1.e-4);
        EXPECT_NEAR(cceSummary.E50, 2.2419, 1.e-4);
        EXPECT_FALSE(cceSummary.e50UsedResistance);
        for (const auto& binResult : cceSummary.binResults)
            EXPECT_FALSE(binResult.isResistanceOnly);
        EXPECT_NEAR(cceSummary.CCE, 2.3689, 1.e-4);
    }

    { // compressor cutoff at 37 degF
        HPWH hpwh;
        hpwh.initPreset("AOSmithHPTS50");
        HPWH::CCE_Summary cceSummary;
        EXPECT_NO_THROW(cceSummary = hpwh.measureCCE()) << "Could not measure CCE.";
        EXPECT_EQ(cceSummary.designation, HPWH::FirstHourRating::Designation::Low);
        EXPECT_NEAR(cceSummary.dailyVolume_L, GAL_TO_L(38.), 1.e-9);
        EXPECT_NEAR(C_TO_F(cceSummary.compressorCutoffT_C), 37., 1.e-9);
        EXPECT_TRUE(cceSummary.binResults.back().isResistanceOnly);
        EXPECT_NEAR(cceSummary.CCE, 3.5084, 1.e-4);
    }
}
